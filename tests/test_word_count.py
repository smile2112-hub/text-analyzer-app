import pytest

from app.services.word_count import count_words, limit_words


def test_count_words_handles_apostrophes_and_hyphenated_words():
    assert count_words("Don't count well-known words twice!") == 6


def test_limit_words_returns_at_most_requested_count():
    text = " ".join(f"word{index}" for index in range(120))

    result = limit_words(text, 100)

    assert count_words(result) == 100


def test_limit_words_rejects_non_positive_limit():
    with pytest.raises(ValueError):
        limit_words("one word", 0)
