# infra

Docker Compose for local development (AMA-31) and demo deployment config (AMA-59).

| File | Content |
|---|---|
| `docker-compose.yml` | `db` (PostgreSQL 16 + pgvector), `backend` (FastAPI, hot reload), `frontend` (Next.js dev server on :3000, hot reload), `mock-api` (Prism, profile `mock`) |
| `../frontend/Dockerfile` | frontend dev image |
| `.env.example` | every variable with a safe default; copy to `.env` (git-ignored) |
| `db/init/` | SQL run once when the database volume is created (enables `vector`). Tables come from Alembic migrations, applied at every backend start |
| `../backend/Dockerfile` | backend image, also used for tests |

## Commands (run inside `infra/`)

| Goal | Command |
|---|---|
| Start db + backend + frontend | `docker compose up --build` (add `-d` to run in the background) |
| Frontend against the mock server | `FRONTEND_API_URL=http://mock-api:4010 FRONTEND_API_MOCK=1 docker compose --profile mock up --build frontend mock-api` |
| Frontend tests | `cd ../frontend && npm ci && npm test` |
| Run the backend tests in the image | `docker compose run --rm backend pytest` |
| Mock API for frontend work | `docker compose --profile mock up mock-api` → http://localhost:4010 |
| Start with the real assistant | in `.env`: `AGENT_PROVIDER=rag`, `BACKEND_EXTRAS=--extra rag`, `ANTHROPIC_API_KEY=…`; put the shared index folder in `data/indexes/`; then `docker compose up --build`. The first start downloads two models (about 1 GB) into the `models` volume |
| Open a SQL shell | `docker compose exec db psql -U ama -d ama` |
| Apply migrations by hand / see the current revision | `docker compose exec backend alembic upgrade head` / `alembic current` |
| Stop | `docker compose down` |
| Stop and delete the database | `docker compose down -v` |

Code under `backend/app/` and `backend/migrations/` is mounted into the container and reloads on save. `contracts/`, `data/` and `docs/` are mounted read-only (module mocks, catalogue vocabulary, contract tests). Uploaded photos live in the `uploads` volume. Rebuild (`--build`) only after changing `pyproject.toml` / `uv.lock`.

## Troubleshooting

- **`port is already allocated` / `address already in use`:** another program uses the port (often a local PostgreSQL on 5432). Set `DB_PORT=5433` (or `BACKEND_PORT`, `MOCK_API_PORT`) in `infra/.env`. Only the host port changes; containers still talk on 5432.
- **`/api/v1/health/ready` returns 503:** the database is not up yet or the credentials changed. Credentials apply only when the volume is first created: after changing `POSTGRES_*`, run `docker compose down -v`.
- **Code changes are not picked up:** the backend uses polling (`WATCHFILES_FORCE_POLLING`); check `docker compose logs -f backend` for a reload line or an import error.
- **Mock server exits at start:** it needs `docs/03-api/openapi.yaml` from the API-contract task.
