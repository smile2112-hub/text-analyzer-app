import re

_WORD_PATTERN = re.compile(r"\b[\w]+(?:['’][\w]+)*\b")


def count_words(text: str) -> int:
    return sum(1 for _ in _WORD_PATTERN.finditer(text))


def limit_words(text: str, maximum: int = 100) -> str:
    if maximum < 1:
        raise ValueError("maximum must be at least one")
    matches = list(_WORD_PATTERN.finditer(text))
    if len(matches) <= maximum:
        return text.strip()
    return text[: matches[maximum].start()].strip()
