# Text Analyzer App

A full-stack reflection analyzer built with React, TypeScript, FastAPI,
PostgreSQL, and Gemini. Signed-in users write exactly ten reflections of 150 to
250 words. Gemini creates one combined analysis, the backend enforces a 100-word
maximum, and each user can revisit their own saved submissions.

See [CODE_GUIDE.md](./CODE_GUIDE.md) for the function map and focused
change/test commands.

## Stack

- React 19, TypeScript and Vite
- FastAPI and Pydantic
- PostgreSQL with SQLAlchemy 2 and Alembic
- Neon PostgreSQL for hosted deployments; local PostgreSQL for development
- Google Gemini API, called only by the backend
- JWT held in a short-lived, HTTP-only cookie

## Project layout

```text
Text Analyzer App/
|-- app/
|   |-- api/
|   |   |-- auth.py
|   |   |-- dependencies.py
|   |   `-- submissions.py
|   |-- core/
|   |   |-- config.py
|   |   `-- security.py
|   |-- db/
|   |   |-- models.py
|   |   `-- session.py
|   |-- services/
|   |   |-- gemini.py
|   |   `-- word_count.py
|   |-- main.py
|   `-- schemas.py
|-- alembic/versions/0001_initial_schema.py
|-- frontend/src/
|   |-- App.tsx
|   |-- main.tsx
|   `-- styles.css
|-- tests/
|   |-- test_api.py
|   |-- test_config.py
|   |-- test_gemini.py
|   |-- test_schemas.py
|   |-- test_security.py
|   `-- test_word_count.py
|-- .env.example
|-- CODE_GUIDE.md
|-- Dockerfile
|-- docker-compose.yml
|-- render.yaml
|-- requirements.txt
`-- frontend/package.json
```

## Configure secrets

Copy the safe local configuration:

```powershell
Copy-Item .env.example .env
```

Open `.env` in your editor and add your Gemini key to `GEMINI_API_KEY`. **Do not
paste API keys into chat, commit `.env`, or place a Gemini key in the React
frontend.** Without a key, the API reports an actionable error instead of
silently returning fake analysis.

For Neon, use its direct connection string, switch the scheme to
`postgresql+asyncpg://`, and set the SSL query option to `ssl=require`.
URL-encode special characters in credentials. Keep the connection string
secret. The example URL connects to the local PostgreSQL service used by
Docker Compose.

Before deploying, generate a unique JWT signing key (at least 32 characters),
set `APP_ENV=production` and `JWT_COOKIE_SECURE=true`, and configure
`CORS_ORIGINS` for the deployed UI origin. The production config rejects the
local-only JWT secret and insecure cookies.

## Run with Docker

Prerequisites: Docker Desktop with Compose, and a Gemini API key for live
analysis.

```powershell
Copy-Item .env.example .env
# Add GEMINI_API_KEY and, if desired, the Neon DATABASE_URL to .env.
docker compose up --build -d
docker compose ps
```

Open `http://localhost:8000`. FastAPI serves the production React build and
provides interactive API documentation at `http://localhost:8000/docs`.
Alembic applies the schema migration when the app container starts. Local
PostgreSQL data persists in the `text_analyzer_data` Docker volume.

## Run without Docker

Install Python 3.11+, Node.js 22+, and PostgreSQL 15+ with its server running,
or configure a dedicated Neon development database. The PostgreSQL database
and role must exist before running migrations. For a local PostgreSQL install,
create them using `psql` as a PostgreSQL administrator:

```sql
CREATE USER text_analyzer WITH PASSWORD 'local-only-text-analyzer-password';
CREATE DATABASE text_analyzer_db OWNER text_analyzer;
```

Copy `.env.example` to `.env` and set `DATABASE_URL` to use `localhost` for a
local PostgreSQL server, or enter your Neon connection string. Never use a
production database for tests; the API tests create and delete records.
Then run these commands from the project root.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload
```

In another PowerShell window:

```powershell
Set-Location frontend
npm ci
npm run dev
```

Visit `http://127.0.0.1:5173`. Vite proxies `/auth`, `/submissions`, and
`/health` to FastAPI on port 8000.

## API

Interactive, generated OpenAPI documentation is available at `/docs`; the
machine-readable schema is at `/openapi.json`.

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/auth/signup` | Create an account and sign in |
| `POST` | `/auth/login` | Sign in |
| `POST` | `/auth/logout` | Clear the session cookie |
| `GET` | `/auth/me` | Return the signed-in user |
| `POST` | `/submissions` | Validate ten texts, analyze and persist the result |
| `GET` | `/submissions` | List the signed-in user's history (`offset`, `limit`) |
| `GET` | `/submissions/{submission_id}` | Get one of the signed-in user's submissions |
| `GET` | `/health` | Check API liveness |

State-changing requests require the `X-Requested-With: TextAnalyzer` header.
FastAPI documents the request schemas, authentication cookie and validation
responses automatically. Submission lookups are always scoped to the signed-in
user; another user's ID returns 404.

## Database design

```mermaid
erDiagram
    USERS ||--o{ SUBMISSIONS : creates
    SUBMISSIONS ||--|{ SUBMISSION_ITEMS : contains
    SUBMISSIONS ||--o| ANALYSES : produces
    USERS {
        uuid id PK
        string email UK
        string password_hash
        timestamptz created_at
    }
    SUBMISSIONS {
        uuid id PK
        uuid user_id FK
        string status
        timestamptz created_at
    }
    SUBMISSION_ITEMS {
        uuid id PK
        uuid submission_id FK
        smallint position
        text content
        smallint word_count
    }
    ANALYSES {
        uuid id PK
        uuid submission_id FK_UK
        text analysis_text
        smallint word_count
        string model_used
        timestamptz created_at
    }
```

Alembic owns the schema; application startup never calls `create_all()`. Unique
email and `(submission_id, position)` constraints prevent duplicate account
identities and item positions. Database checks constrain item positions to
1–10, input word counts to 150–250, and saved analysis word counts to 1–100.
The API enforces that every submitted set contains exactly ten texts.

## Word counts and AI

The browser shows a live word count and per-text validation. FastAPI repeats
validation before making any AI request, so browser-side checks are not a
security boundary. Gemini receives all ten texts in one backend request. The
backend counts words in the returned text and truncates it at the 100th word
before saving it; the database also rejects analysis counts above 100. Gemini
timeouts and transient errors get one bounded retry, then return HTTP 503. No
analysis or submission is saved when the AI request fails.

## Authentication and privacy

Passwords are hashed with salted scrypt. JWTs are short-lived and stored only in
HTTP-only, SameSite cookies; browser JavaScript cannot read them. Authenticated
routes verify the JWT and constrain every history query by the token's user ID.
Mutating routes require a custom request header and check allowed browser
origins. Set secure cookies and a strong, unique JWT secret in production.
Never commit `.env` or send the Gemini key to the browser.

## Tests

Install test dependencies and run the unit tests:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q tests/test_word_count.py tests/test_schemas.py tests/test_security.py tests/test_config.py tests/test_gemini.py
```

The API tests use the configured PostgreSQL database and stub only the Gemini
HTTP call; they exercise actual registration, cookie authentication, database
constraints, history isolation and persisted analysis behavior:

```powershell
python -m pytest -q
```

For the same tests against the local PostgreSQL Compose service, use the test
container profile:

```powershell
docker compose --profile test run --rm test
```

When running tests against Neon, use a development database because the API
tests create and delete their test accounts. The Compose database is isolated
from production data.

## Deploy on Render with Neon

The recommended assessment deployment is one Render web service for both
FastAPI and the built React app, with Neon PostgreSQL as the database. The
existing Dockerfile builds the frontend and backend into one same-origin
service; Render builds it remotely, so Docker is not needed on your computer.
Keeping the UI and API on one origin avoids cross-site authentication-cookie
issues. A separate Vercel frontend is not used in this setup.

Before deploying, put this project at the root of its own Git repository. The
current project folder is nested inside a different local repository, so do not
connect or push it as part of the unrelated employee-attendance repository.

1. Create a Neon project and copy its **direct** connection string. The service
   runs Alembic migrations at startup, so use the direct endpoint rather than
   Neon’s pooled endpoint. Convert it to the async SQLAlchemy URL format
   described above.
2. Push the project to its dedicated GitHub repository. Do not include `.env`;
   it is ignored by Git. For a new empty repository named
   `text-analyzer-app`, run these commands from the project directory:

   ```powershell
   git init
   git add .
   git commit -m "Build text analyzer app"
   git branch -M main
   git remote add origin https://github.com/smile2112-hub/text-analyzer-app.git
   git push -u origin main
   ```

   If you choose a different GitHub owner or repository name, update the remote
   URL before pushing.
3. In Render, choose **New → Blueprint**, connect the dedicated repository,
   and deploy the checked-in `render.yaml`.
4. When Render prompts for secrets, enter the Neon connection string as
   `DATABASE_URL` and a newly rotated Gemini key as `GEMINI_API_KEY`. Render
   generates `JWT_SECRET_KEY`; the Blueprint enables secure cookies and
   production configuration. Never put secrets in `render.yaml` or Git.
5. After deployment, open the service URL shown in Render. Check `/health` and
   `/docs`, then test sign-up, login, a ten-text submission, history, and
   logout. The app reads Render's `RENDER_EXTERNAL_URL` automatically for
   origin validation. If you add a custom domain, add its exact origin to
   `CORS_ORIGINS` in the Render environment settings.

Render's Free web services spin down after 15 minutes without traffic and can
take about a minute to wake up. Use Neon for persistent data: Render's Free
PostgreSQL databases expire after 30 days. These free-tier limits are suitable
for an assessment demo, not a production availability guarantee.

### Assumptions

1. A submission is saved only after Gemini returns a valid analysis; AI failures
   are reported so the user can retry instead of storing an incomplete result.
2. The React app is deployed from the same origin as FastAPI to keep the
   HTTP-only authentication cookie secure and straightforward.
