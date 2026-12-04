import pytest

from app.services.gemini import GeminiUnavailableError, _extract_analysis, checked_analysis
from app.services.word_count import count_words


def test_gemini_response_is_capped_at_one_hundred_words():
    generated_text = " ".join(f"insight{index}" for index in range(120))
    payload = {"candidates": [{"content": {"parts": [{"text": generated_text}]}}]}

    result = _extract_analysis(payload)

    assert count_words(result) == 100


def test_analysis_database_validation_counts_capped_text():
    generated_text = " ".join(f"summary{index}" for index in range(130))

    result, total_words = checked_analysis(generated_text)

    assert total_words == 100
    assert total_words == count_words(result)


@pytest.mark.parametrize(
    "payload",
    [[], {}, {"candidates": []}, {"candidates": [None]}],
)
def test_malformed_gemini_response_returns_clear_error(payload):
    with pytest.raises(GeminiUnavailableError):
        _extract_analysis(payload)
