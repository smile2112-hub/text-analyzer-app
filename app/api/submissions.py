from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import joinedload, selectinload

from app.api.dependencies import (
    CurrentUser,
    DatabaseSession,
    VerifiedBrowserRequest,
)
from app.db.models import Analysis, Submission, SubmissionItem
from app.schemas import (
    CreateSubmissionRequest,
    SubmissionResponse,
    SubmissionSummaryResponse,
)
from app.services.gemini import GeminiUnavailableError, analyze_texts, checked_analysis
from app.services.word_count import count_words

router = APIRouter(prefix="/submissions", tags=["submissions"])


@router.post(
    "",
    response_model=SubmissionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Analyze ten texts",
    description=(
        "Submit exactly ten texts, each containing 150 to 250 words. "
        "Requires a signed-in user and the `X-Requested-With: TextAnalyzer` header. "
        "The stored AI analysis is capped at 100 words."
    ),
)
async def create_submission(
    body: CreateSubmissionRequest,
    user: CurrentUser,
    session: DatabaseSession,
    _: VerifiedBrowserRequest,
) -> Submission:
    texts = [item.content for item in body.texts]
    try:
        generated_text, model_used = await analyze_texts(texts)
        analysis_text, analysis_word_count = checked_analysis(generated_text)
    except GeminiUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    submission = Submission(user_id=user.id, status="COMPLETED")
    submission.items = [
        SubmissionItem(
            position=position,
            content=text,
            word_count=count_words(text),
        )
        for position, text in enumerate(texts, start=1)
    ]
    submission.analysis = Analysis(
        analysis_text=analysis_text,
        word_count=analysis_word_count,
        model_used=model_used,
    )
    session.add(submission)
    await session.commit()

    result = await session.scalar(
        select(Submission)
        .options(selectinload(Submission.items), joinedload(Submission.analysis))
        .where(Submission.id == submission.id, Submission.user_id == user.id)
    )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Submission was saved but could not be loaded",
        )
    return result


@router.get(
    "",
    response_model=list[SubmissionSummaryResponse],
    summary="List your past analyses",
)
async def list_submissions(
    user: CurrentUser,
    session: DatabaseSession,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[Submission]:
    result = await session.scalars(
        select(Submission)
        .options(joinedload(Submission.analysis))
        .where(Submission.user_id == user.id)
        .order_by(Submission.created_at.desc(), Submission.id)
        .offset(offset)
        .limit(limit)
    )
    return list(result.unique().all())


@router.get(
    "/{submission_id}",
    response_model=SubmissionResponse,
    summary="Get one of your past submissions",
)
async def get_submission(
    submission_id: UUID,
    user: CurrentUser,
    session: DatabaseSession,
) -> Submission:
    result = await session.scalar(
        select(Submission)
        .options(
            selectinload(Submission.items),
            joinedload(Submission.analysis),
        )
        .where(Submission.id == submission_id, Submission.user_id == user.id)
    )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Submission not found",
        )
    return result
