import asyncio

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.dependencies import (
    CurrentUser,
    DatabaseSession,
    VerifiedBrowserRequest,
)
from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.db.models import User
from app.schemas import LoginRequest, SignupRequest, UserResponse

router = APIRouter(prefix="/auth", tags=["authentication"])


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=settings.auth_cookie_name,
        value=token,
        max_age=settings.access_token_minutes * 60,
        httponly=True,
        secure=settings.jwt_cookie_secure,
        samesite="lax",
        path="/",
    )


@router.post(
    "/signup",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create an account",
)
async def signup(
    body: SignupRequest,
    response: Response,
    session: DatabaseSession,
    _: VerifiedBrowserRequest,
) -> User:
    password_hash = await asyncio.to_thread(hash_password, body.password)
    user = User(email=body.email, password_hash=password_hash)
    session.add(user)
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        ) from exc
    await session.refresh(user)
    _set_session_cookie(response, create_access_token(user.id))
    return user


@router.post("/login", response_model=UserResponse, summary="Sign in")
async def login(
    body: LoginRequest,
    response: Response,
    session: DatabaseSession,
    _: VerifiedBrowserRequest,
) -> User:
    user = await session.scalar(select(User).where(User.email == body.email))
    if user is None or not await asyncio.to_thread(
        verify_password, body.password, user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email or password is incorrect",
        )
    _set_session_cookie(response, create_access_token(user.id))
    return user


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Sign out",
)
async def logout(
    response: Response,
    _: VerifiedBrowserRequest,
) -> Response:
    response.delete_cookie(
        key=settings.auth_cookie_name,
        path="/",
        httponly=True,
        secure=settings.jwt_cookie_secure,
        samesite="lax",
    )
    return response


@router.get("/me", response_model=UserResponse, summary="Get the signed-in user")
async def get_me(user: CurrentUser) -> User:
    return user
