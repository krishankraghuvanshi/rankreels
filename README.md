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

## Interview demo

Open **Compare** after signing in. Both columns use your onboarding interests and the same curated catalog of 39 Shorts. The left column shares feedback with Watch. The right column is a second persistent profile scoped to your account.

1. Choose a Short whose topics you want to demonstrate. Save it on the left and skip it on the right.
2. Compare the five highest-ranked results, their point breakdowns, and their positions in the other feed. Undo either decision to see its contribution disappear.
3. Reload to verify persistence. Open Watch to see the personal ranking and revisit saved videos in the feedback history.

Each matching interest adds two points. Each saved Short adds three points per shared topic and each skipped Short subtracts two. Ties follow catalog order. An explicit decision removes that Short from future candidates until undone. Changing a decision replaces its prior contribution. Browsing to the next video is neutral. The model uses account feedback and supports a cold start without engagement statistics.

The catalog stores creator attribution, video IDs and editorial topic tags. YouTube hosts the media. Availability can vary by region and creator settings.
