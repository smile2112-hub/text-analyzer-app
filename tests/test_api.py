from uuid import uuid4

import httpx
import pytest
import pytest_asyncio
from sqlalchemy import delete

from app.db.models import User
from app.db.session import SessionFactory
from app.main import app
from app.services.word_count import count_words

_BROWSER_HEADERS = {"X-Requested-With": "TextAnalyzer"}


@pytest_asyncio.fixture
async def account_client():
    email = f"reader-{uuid4().hex}@textanalyzer.test"
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://testserver",
    ) as client:
        response = await client.post(
            "/auth/signup",
            headers=_BROWSER_HEADERS,
            json={"email": email, "password": "assessment-password"},
        )
        assert response.status_code == 201
        yield client, email

    async with SessionFactory() as session:
        await session.execute(delete(User).where(User.email == email))
        await session.commit()


@pytest_asyncio.fixture
async def another_account_client():
    email = f"reader-{uuid4().hex}@textanalyzer.test"
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://testserver",
    ) as client:
        response = await client.post(
            "/auth/signup",
            headers=_BROWSER_HEADERS,
            json={"email": email, "password": "assessment-password"},
        )
        assert response.status_code == 201
        yield client

    async with SessionFactory() as session:
        await session.execute(delete(User).where(User.email == email))
        await session.commit()


def _valid_texts(count: int = 10) -> dict[str, list[dict[str, str]]]:
    reflection = " ".join(f"reflection{index}" for index in range(200))
    return {"texts": [{"content": reflection} for _ in range(count)]}


@pytest.mark.asyncio
async def test_signup_login_and_logout(account_client):
    client, email = account_client

    me = await client.get("/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == email
    assert "password_hash" not in me.json()

    logged_out = await client.post("/auth/logout", headers=_BROWSER_HEADERS)
    assert logged_out.status_code == 204
    assert (await client.get("/auth/me")).status_code == 401

    logged_in = await client.post(
        "/auth/login",
        headers=_BROWSER_HEADERS,
        json={"email": email, "password": "assessment-password"},
    )
    assert logged_in.status_code == 200
    assert (await client.get("/auth/me")).status_code == 200


@pytest.mark.asyncio
async def test_submission_is_validated_analyzed_and_saved_to_history(
    account_client,
    monkeypatch,
):
    client, _ = account_client
    generated_analysis = " ".join(f"takeaway{index}" for index in range(120))

    async def fake_analyze_texts(texts: list[str]) -> tuple[str, str]:
        assert len(texts) == 10
        return generated_analysis, "gemini-test"

    monkeypatch.setattr("app.api.submissions.analyze_texts", fake_analyze_texts)
    response = await client.post(
        "/submissions",
        headers=_BROWSER_HEADERS,
        json=_valid_texts(),
    )

    assert response.status_code == 201
    saved = response.json()
    assert len(saved["items"]) == 10
    assert all(item["word_count"] == 200 for item in saved["items"])
    assert saved["analysis"]["word_count"] == 100
    assert count_words(saved["analysis"]["analysis_text"]) == 100

    history = await client.get("/submissions")
    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["id"] == saved["id"]

    detail = await client.get(f"/submissions/{saved['id']}")
    assert detail.status_code == 200
    assert len(detail.json()["items"]) == 10


@pytest.mark.asyncio
async def test_submission_requires_sign_in():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://testserver",
    ) as client:
        response = await client.post(
            "/submissions",
            headers=_BROWSER_HEADERS,
            json=_valid_texts(),
        )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_submission_rejects_text_outside_word_range(account_client):
    client, _ = account_client
    too_short = " ".join(f"reflection{index}" for index in range(149))
    payload = {"texts": [{"content": too_short} for _ in range(10)]}

    response = await client.post(
        "/submissions",
        headers=_BROWSER_HEADERS,
        json=payload,
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_submission_ids_are_scoped_to_the_signed_in_user(
    account_client,
    another_account_client,
    monkeypatch,
):
    client, _ = account_client

    async def fake_analyze_texts(texts: list[str]) -> tuple[str, str]:
        return "A short combined analysis.", "gemini-test"

    monkeypatch.setattr("app.api.submissions.analyze_texts", fake_analyze_texts)
    response = await client.post(
        "/submissions",
        headers=_BROWSER_HEADERS,
        json=_valid_texts(),
    )
    monkeypatch.undo()
    assert response.status_code == 201
    submission_id = response.json()["id"]
    foreign_record = await another_account_client.get(f"/submissions/{submission_id}")
    assert foreign_record.status_code == 404
