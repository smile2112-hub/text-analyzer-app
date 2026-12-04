import pytest
from pydantic import ValidationError

from app.schemas import CreateSubmissionRequest, SignupRequest
from app.services.word_count import count_words


def make_text(word_count: int) -> str:
    return " ".join(f"word{index}" for index in range(word_count))


@pytest.mark.parametrize("word_count", [150, 200, 250])
def test_submission_accepts_text_at_allowed_word_counts(word_count):
    submission = CreateSubmissionRequest(
        texts=[{"content": make_text(word_count)} for _ in range(10)]
    )

    assert len(submission.texts) == 10
    assert all(count_words(item.content) == word_count for item in submission.texts)


@pytest.mark.parametrize("word_count", [149, 251])
def test_submission_rejects_text_outside_allowed_word_counts(word_count):
    with pytest.raises(ValidationError):
        CreateSubmissionRequest(
            texts=[{"content": make_text(word_count)} for _ in range(10)]
        )


@pytest.mark.parametrize("text_count", [9, 11])
def test_submission_requires_exactly_ten_texts(text_count):
    with pytest.raises(ValidationError):
        CreateSubmissionRequest(
            texts=[{"content": make_text(200)} for _ in range(text_count)]
        )


def test_signup_normalizes_email():
    signup = SignupRequest(email="  Person@Example.Invalid ", password="strong-password")

    assert signup.email == "person@example.invalid"
