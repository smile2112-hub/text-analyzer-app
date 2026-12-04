import re
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.services.word_count import count_words

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class SignupRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        normalized = value.strip().casefold()
        if not _EMAIL_PATTERN.fullmatch(normalized):
            raise ValueError("Enter a valid email address")
        return normalized


class LoginRequest(SignupRequest):
    pass


class UserResponse(BaseModel):
    id: UUID
    email: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TextItemInput(BaseModel):
    content: str = Field(min_length=1, max_length=15000)

    @field_validator("content")
    @classmethod
    def validate_content_length(cls, value: str) -> str:
        value = value.strip()
        word_count = count_words(value)
        if not 150 <= word_count <= 250:
            raise ValueError(
                f"Text must contain 150 to 250 words; received {word_count}"
            )
        return value


class CreateSubmissionRequest(BaseModel):
    texts: list[TextItemInput] = Field(min_length=10, max_length=10)


class SubmissionItemResponse(BaseModel):
    position: int
    content: str
    word_count: int

    model_config = ConfigDict(from_attributes=True)


class AnalysisResponse(BaseModel):
    analysis_text: str
    word_count: int
    model_used: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SubmissionSummaryResponse(BaseModel):
    id: UUID
    created_at: datetime
    status: str
    analysis: AnalysisResponse | None


class SubmissionResponse(SubmissionSummaryResponse):
    items: list[SubmissionItemResponse]
