# ReelRank

ReelRank is a personalized short-video discovery project. The foundation includes account registration, login, session renewal and logout, interest onboarding, profile editing, and an initial catalog schema. See the [architecture and implementation plan](docs/architecture.md) for the video, events, recommendation, evaluation, and production milestones.

## Run locally

Install Docker with the Compose plugin. From the repository root, generate local secrets once before creating the database volume. See `.env.example` for the supported settings.

```sh
umask 077
printf 'POSTGRES_PASSWORD=%s\nJWT_SECRET=%s\n' \
  "$(openssl rand -hex 24)" "$(openssl rand -hex 32)" > .env
docker compose up --build --wait
```

Open [ReelRank](http://localhost:8080). Register, choose interests, save them, and reload the page to verify the session and profile persist. The database persists across ordinary Compose restarts.

| Endpoint | Purpose |
| --- | --- |
| `GET /api/health/live` | Process liveness |
| `GET /api/health/ready` | PostgreSQL schema and Redis connectivity |
| `POST /api/v1/auth/register`, `/login`, `/refresh`, `/logout` | Session lifecycle |
| `GET /api/v1/interests` | Supported interest options |
| `GET /api/v1/me`, `PUT /api/v1/me` | Authenticated profile and interests |

For local hot reload with dependencies already running, set `DATABASE_URL`, `REDIS_URL`, `JWT_SECRET`, `BROWSER_ORIGIN=http://localhost:5173`, and `COOKIE_SECURE=false` in the API environment. Start the API from `backend/` with `uvicorn app.main:create_app --factory --reload` and start Vite from `frontend/` with `npm ci && npm run dev`. Apply migrations with `alembic upgrade head`.

## Run automated checks

Use Python 3.12+ and Node 22.12+. Set `DATABASE_URL` to a disposable PostgreSQL database named `reelrank_test` and `REDIS_URL` to a test Redis instance. Pytest migrates the test schema up and down.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
(cd backend && python -m pip install -e . --group dev)
(cd backend && ruff check . && ruff format --check .)
(cd backend && JWT_SECRET="$(openssl rand -hex 32)" pytest -q)
npm --prefix frontend ci
npm --prefix frontend run build
```

## Operational notes

Compose binds the web service to loopback. The API trusts forwarded client addresses in Compose because it is internal and the web proxy replaces the forwarded header with the connection address. At deployment, place the proxy behind TLS, use an HTTPS `BROWSER_ORIGIN`, set `COOKIE_SECURE=true`, and restrict proxy-header trust to the actual proxy boundary. The example database URL interpolates a hex password. URL-encode reserved characters if supplying your own. Keep the initial Postgres password with its volume and use a database password rotation procedure for changes.

Remaining account hardening includes automated expiry cleanup for session rows, email verification, password recovery, and account export and deletion as the user-owned data model expands. The initial Redis limiter groups requests by client IP.

## Resume here

The Watch page currently embeds four curated YouTube Shorts. The browser orders them by the signed-in user's selected interests.

The next interview demo should let two profiles start with identical interests, collect saves and skips independently, and compare their next feeds side by side. Start by expanding the catalog to 30–50 distinct Shorts with creator attribution and topic tags. Then persist idempotent feedback per profile, score candidates with explainable topic weights, and show both the ranking differences and the underlying feedback. Verify that undoing feedback updates the ranking and that one profile's events cannot change another profile's preferences.
