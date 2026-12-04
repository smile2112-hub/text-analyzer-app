# Code Guide

This guide maps the assignment's features to the source files and gives focused
commands for changing and checking them. Run project commands from the
`Text Analyzer App` directory.

## Function map

| Assignment area | Main code | Change and verify |
|---|---|---|
| Sign up, login and logout | `app/api/auth.py`: `signup`, `login`, `logout`; `app/core/security.py`: `hash_password`, `verify_password`, `create_access_token`, `get_token_user_id` | Change account behavior in the auth router. Run `python -m pytest -q tests/test_security.py tests/test_api.py`. |
| Login-required endpoints | `app/api/dependencies.py`: `get_current_user`, `require_browser_request` | Change cookie verification or browser request checks here. Run `python -m pytest -q tests/test_api.py`. |
| Exactly ten inputs and 150–250 words | `app/schemas.py`: `TextItemInput`, `CreateSubmissionRequest`; `app/services/word_count.py`: `count_words` | Change the server-side input contract and matching live counter in `frontend/src/App.tsx`. Run `python -m pytest -q tests/test_schemas.py tests/test_word_count.py`. |
| Gemini analysis and 100-word limit | `app/services/gemini.py`: `analyze_texts`, `_extract_analysis`, `checked_analysis`, `app/services/word_count.py`: `limit_words` | Change model settings in `.env`, not in React. Run `python -m pytest -q tests/test_gemini.py tests/test_word_count.py`. |
| Save submission and analysis | `app/api/submissions.py`: `create_submission`; `app/db/models.py`: `Submission`, `SubmissionItem`, `Analysis` | Change transactional persistence here and add an Alembic migration for database changes. Run `docker compose --profile test run --rm test`. |
| User-scoped history | `app/api/submissions.py`: `list_submissions`, `get_submission` | Keep every lookup scoped by `user.id`. Run `docker compose --profile test run --rm test`. |
| React screens and browser requests | `frontend/src/App.tsx`: `AuthScreen`, `TextEntry`, `AnalysisView`, `App`, `request`; `frontend/src/styles.css` | Update UI and API payloads here. Run `npm ci; npm run build` from `frontend`. |
| Database schema changes | `app/db/models.py`; `alembic/versions/0001_initial_schema.py` | Add a new Alembic revision; don't edit an already-applied migration. Run `alembic revision --autogenerate -m "describe the schema change"` then `alembic upgrade head`. |
| App settings and allowed origins | `app/core/config.py`; `.env.example`; `render.yaml` | Keep setting names in sync with this guide and `README.md`. Run `python -m pytest -q tests/test_config.py tests/test_security.py`. |
| API docs and serving the built UI | `app/main.py` | FastAPI builds `/docs` and `/openapi.json`; run `docker compose up --build -d` to serve the compiled React app. |
| Render deployment | `render.yaml`; `Dockerfile`; `app/core/config.py` | Render builds the Dockerfile remotely. Set secrets in Render, then verify `/health` and `/docs`. |

## Local commands

### Configure and run

```powershell
Copy-Item .env.example .env
# Add GEMINI_API_KEY to the local .env file. Never commit or share it.
docker compose up --build -d
```

For Neon, set `DATABASE_URL` in `.env` to the Neon asyncpg URL. Use a URL with
`postgresql+asyncpg://` and `ssl=require`. The `.env` file is Git-ignored.
For local development without Docker, install PostgreSQL, create the
`text_analyzer` role and `text_analyzer_db` database, and use `localhost` in
`DATABASE_URL`.

### Unit tests and React build

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q tests/test_word_count.py tests/test_schemas.py tests/test_security.py tests/test_gemini.py
Set-Location frontend
npm ci
npm run build
```

### PostgreSQL-backed API tests

```powershell
docker compose --profile test run --rm test
```

These tests use PostgreSQL and stub the Gemini call. They require a disposable
development database and do not require a Gemini API key.
