import asyncio
from typing import Any

import httpx

from app.core.config import settings
from app.services.word_count import count_words, limit_words


class GeminiUnavailableError(Exception):
    pass


def _extract_analysis(payload: dict[str, Any]) -> str:
    if not isinstance(payload, dict):
        raise GeminiUnavailableError("Gemini returned an invalid response")
    candidates = payload.get("candidates")
    if not isinstance(candidates, list) or not candidates or not isinstance(candidates[0], dict):
        raise GeminiUnavailableError("Gemini returned no analysis")
    content = candidates[0].get("content", {})
    if not isinstance(content, dict):
        raise GeminiUnavailableError("Gemini returned an invalid analysis")
    parts = content.get("parts", [])
    if not isinstance(parts, list):
        raise GeminiUnavailableError("Gemini returned an invalid analysis")
    text = " ".join(
        part["text"].strip()
        for part in parts
        if isinstance(part, dict) and isinstance(part.get("text"), str)
    ).strip()
    if not text:
        raise GeminiUnavailableError("Gemini returned an empty analysis")
    return limit_words(text, 100)


async def analyze_texts(texts: list[str]) -> tuple[str, str]:
    if settings.gemini_api_key is None:
        raise GeminiUnavailableError("Set GEMINI_API_KEY in .env to enable AI analysis")

    numbered_texts = "\n\n".join(
        f"Text {index}:\n{text}" for index, text in enumerate(texts, start=1)
    )
    prompt = (
        "Analyze these ten texts together. Write one concise combined analysis "
        "covering shared themes, overall tone, and key takeaways. Do not invent "
        "facts. The response must contain no more than 100 words.\n\n"
        f"{numbered_texts}"
    )
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.gemini_model}:generateContent"
    )
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 400},
    }

    try:
        async with httpx.AsyncClient(timeout=settings.gemini_timeout_seconds) as client:
            for attempt in range(2):
                try:
                    response = await client.post(
                        url,
                        headers={
                            "Content-Type": "application/json",
                            "x-goog-api-key": settings.gemini_api_key.get_secret_value(),
                        },
                        json=body,
                    )
                    if response.status_code in {429, 500, 502, 503, 504}:
                        if attempt == 0:
                            await asyncio.sleep(0.5)
                            continue
                        raise GeminiUnavailableError(
                            "Gemini is temporarily unavailable; try again shortly"
                        )
                    response.raise_for_status()
                    try:
                        result = _extract_analysis(response.json())
                    except (ValueError, TypeError) as exc:
                        raise GeminiUnavailableError(
                            "Gemini returned an invalid response"
                        ) from exc
                    return result, settings.gemini_model
                except httpx.TimeoutException as exc:
                    if attempt == 0:
                        continue
                    raise GeminiUnavailableError("Gemini request timed out") from exc
                except httpx.HTTPStatusError as exc:
                    raise GeminiUnavailableError(
                        f"Gemini returned HTTP {exc.response.status_code}"
                    ) from exc
                except httpx.RequestError as exc:
                    if attempt == 0:
                        continue
                    raise GeminiUnavailableError("Could not reach Gemini") from exc
    except httpx.RequestError as exc:
        raise GeminiUnavailableError("Could not reach Gemini") from exc

    raise GeminiUnavailableError("Gemini did not return an analysis")


def checked_analysis(text: str) -> tuple[str, int]:
    capped_text = limit_words(text, 100)
    word_count = count_words(capped_text)
    if not capped_text or word_count > 100:
        raise GeminiUnavailableError("Gemini returned an invalid analysis")
    return capped_text, word_count
