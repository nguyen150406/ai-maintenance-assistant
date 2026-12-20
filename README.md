# AI Maintenance Assistant

An evidence-grounded AI assistant for equipment maintenance and troubleshooting (multi-device, multi-brand). University capstone project of a 3-member team.

> **Status:** Sprint 0 — project foundation. No production AI components exist yet; see the backlog for the plan.

## What it will do

- Identify a device (brand, model) and error code from text or images (OCR / vision).
- Retrieve compatible technical documentation and answer with citations (RAG).
- Run an interactive, FSM-controlled diagnosis with a deterministic Safety Gate.
- Escalate unsafe or unresolved cases and draft a work order.

## Repository layout

| Path | Purpose | Jira Epic |
|---|---|---|
| `backend/` | FastAPI modular monolith (devices, sessions, OCR, KB, retrieval, agent, safety, LLM adapter) | AMA-7 (+ AMA-3/4/5/6 modules) |
| `frontend/` | Next.js web application | AMA-7 |
| `contracts/` | JSON Schemas and fixtures shared by modules and mocks | AMA-7 |
| `data/` | Data schemas, source registry, pipelines (raw copyrighted documents are **not** committed) | AMA-2, AMA-3 |
| `eval/` | Evaluation harness, configs and result tables | AMA-8 |
| `infra/` | Docker Compose and deployment configuration | AMA-9 |
| `docs/` | Requirements, architecture, API, AI design, evaluation, ADRs | all |

The layout is a proposal that will be confirmed by the architecture task (AMA-16).

## Project management

- Jira project **AMA**: Epics AMA-2 … AMA-9, Tasks from AMA-10 on (Jira is the source of truth for the current list). The backlog is focused on Information Retrieval (retrieval pipeline, interactive retrieval, IR evaluation).
- Backlog and Sprint 0 plan: [`docs/00-planning/`](docs/00-planning/).
- Every branch, commit and PR references a Jira key — see [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

No open-source licence: all rights reserved by the project team. The repository is public on GitHub, which does not grant a licence to reuse the code. Third-party manuals are not redistributed (`data/raw/` is git-ignored).

## Getting started

Requirements: Git, Docker Desktop (or Docker Engine with Compose v2). For running tests without Docker: [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/nguyen150406/ai-maintenance-assistant.git
cd ai-maintenance-assistant/infra
cp .env.example .env          # optional: without .env the stack runs the mock LLM (no key)
docker compose up --build -d
curl http://localhost:8000/api/v1/health/ready
# {"status":"ready","index_version":null,"modules":{"db":"ok","devices":"mock","agent":"mock","ocr":"mock","llm":"mock"}}
```

`mock` means the module answers from `contracts/fixtures` (system-design.md §2.1). `devices` is `degraded` (empty catalogue) until a vocabulary exists in `data/vocab/` or `contracts/fixtures/vocab/`. The database tables are created by migrations when the backend starts.

- Web app: http://localhost:3000 (register an account on first use).
- API docs (Swagger UI): http://localhost:8000/docs
- Backend tests: `docker compose run --rm backend pytest`, or `cd backend && uv run pytest` without Docker.
- Mock API for frontend work: `docker compose --profile mock up mock-api` → http://localhost:4010. To run the web app against it, see [frontend/README.md](frontend/README.md).
- Port conflicts and other problems: [infra/README.md](infra/README.md#troubleshooting).

The project LLM is Claude Haiku 5.5: put your `ANTHROPIC_API_KEY` in `infra/.env` (`LLM_PROVIDER=anthropic`, `LLM_MODEL=claude-haiku-5-5` are already set there), then `docker compose up -d` again. OCR also runs on Claude Haiku 5.5 vision (`OCR_PROVIDER=anthropic`, same key). Without a key, set `LLM_PROVIDER=mock` and `OCR_PROVIDER=mock`. An OpenAI-compatible provider (`groq`, `openai_compat`) remains an option.
