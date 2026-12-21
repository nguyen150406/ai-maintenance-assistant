# backend

FastAPI modular monolith (system-design.md §2). Skeleton and core APIs: AMA-28. API contract: [openapi.yaml](../docs/03-api/openapi.yaml) (AMA-17). Tables: [database-erd.md](../docs/02-architecture/database-erd.md) (AMA-18).

## Run

The usual way is Docker Compose ([infra/README.md](../infra/README.md)): it starts PostgreSQL, applies the migrations and serves http://localhost:8000/docs.

Without Docker, against any PostgreSQL:

```bash
cd backend
export DATABASE_URL=postgresql+psycopg://ama:ama@localhost:5433/ama
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

The real assistant (`AGENT_PROVIDER=rag`) needs an index in `data/indexes/` (build it with `data/`, or copy the shared one) and an Anthropic key.

```bash
cd backend
export AGENT_PROVIDER=rag LLM_PROVIDER=anthropic OCR_PROVIDER=anthropic ANTHROPIC_API_KEY=...
uv run --extra rag uvicorn app.main:app      # models load in the background; readiness shows retrieval "ok"
```

One turn takes about 6 s (p95 below 8 s on an Apple M4); the first start downloads the models.

## Tests

```bash
cd backend
uv run pytest        # offline: SQLite, no network, no API key
uv run ruff check . && uv run ruff format --check .
```

The dense retriever tests (`app/tests/test_dense.py`) need PostgreSQL with pgvector and the `dense` extra; they are skipped otherwise:

```bash
docker compose -f ../infra/docker-compose.yml up -d db
KB_TEST_DATABASE_URL=postgresql+psycopg://ama:ama@localhost:5432/ama uv run --extra dense pytest app/tests/test_dense.py
```

They check that its filters and MaxP ranking equal the data pipeline's (`data/pipeline/lexical.allowed`).

The tests check these contracts:
- **API contract.** Every API test response is validated against `openapi.yaml` (`app/tests/contract.py`): status code, body schema and `X-Request-ID`. A test also checks that the app serves exactly the documented operations.
- **Module fixtures.** Every file in `contracts/fixtures/modules/` must load into its module DTO.
- **Migrations.** The migrations must produce exactly the schema the models describe.

## Layout

```
app/
├── main.py              # app factory: settings, engine, module wiring, routers
├── core/                # settings, db (Base, types), web (request id, Error shape), api_models, shared types
├── api/deps.py          # DI: db session, current user, services
├── api/v1/              # thin routers, one per openapi tag
└── modules/<name>/      # interface.py (public) · service.py · mock.py · tables.py (own tables only)
migrations/              # Alembic; versions/NNNN_<slug>.py
```

| Module | State | Notes |
|---|---|---|
| `auth` | real | Argon2id passwords; opaque cookie token, only its sha256 stored. No rate limit yet |
| `devices` | real | Catalogue from `data/vocab/*.jsonl`. Falls back to `contracts/fixtures/vocab` (readiness `mock`); with neither, the lists are empty (readiness `degraded`) |
| `sessions` | real | Lifecycle, turns, traces, audit log, uploads (JPEG/PNG sniffed, size limit, random names). EXIF is not stripped yet |
| `work_orders` | real | Status machine OPEN → IN_PROGRESS → DONE, or → CANCELLED |
| `agent` | real / mock | `AGENT_PROVIDER=rag`: the FSM over retrieval, generation and the Safety Gate (agent-design.md A6). `mock` (default, tests): replays the fixtures |
| `ocr` | real / mock | `OCR_PROVIDER=anthropic`: Claude Haiku 5.5 vision reads the photo (structured output), then the readings are mapped to KB ids with the catalogue (`ocr/service.py`, docs/04-ai/ocr-design.md). `mock` (default, tests): every photo reads as an uncertain Samsung 5C |
| `safety` | real | Rules of `data/pipeline/safety.py` for the user's text and for every step; two more rules (`SAF-STEP-001`, `-002`) use the flags the generator sets |
| `retrieval` | real | `eval/systems/current-best.yaml` through `data/pipeline/evaluate.py`, so the app runs the measured system. If the LLM reranker fails or is slow, the first ranking is used (`rerank_skipped`) |
| `rag` | real | One LLM call returns a cited answer and cited steps as JSON (`data/pipeline/steps.py`, experiment G7) |
| `retrieval/dense.py` | real (AMA-65) | Dense first stage over `kb.chunks` (pgvector), for the retrieval facade. Needs the `dense` extra and a loaded KB index (below) |
| `llm` | real | See below |

### Knowledge base index (dense retrieval)

The backend reads the `kb` schema; the data pipeline writes it. Re-indexing is reproducible from the committed `data/configs/kb.yaml`: `build` makes an immutable index version (chunks, BM25, embeddings) and `load-db` loads it, replacing only that version's rows.

```bash
cd data
uv sync --extra dense --extra db
uv run python -m pipeline build                       # or reuse a shared frozen version in data/indexes/
DATABASE_URL=postgresql://ama:ama@localhost:5432/ama uv run python -m pipeline load-db --version <index_version>
```

`DenseRetriever(engine, index_version)` takes the embedding model, revision and query prefix from that version's manifest; with no version it uses the latest loaded one.

To replace a mock, implement the Protocol in `service.py` and change one line in `main.py`. Readiness then reports the module as `ok`.

### Changing the schema

1. Edit the module's `tables.py` and `docs/02-architecture/database-erd.md`.
2. Generate the migration: `uv run alembic revision --autogenerate -m "<what>"` (needs `DATABASE_URL`; a throwaway SQLite URL is enough). Review the generated file.
3. Run `uv run pytest`. `test_migrations` fails if the models and the migrations differ.

### `app/modules/llm` (AMA-29)

Provider-agnostic chat and tool-calling client (ADR-0005, module-interfaces.md §8). The project LLM is **Claude Haiku 5.5** (`LLM_PROVIDER=anthropic`, `claude-haiku-5-5`, chosen 2026-12-18); the OpenAI-compatible provider (Groq, a local llama-server) stays as an option.

| File | Content |
|---|---|
| `interface.py` | DTOs (`ChatRequest`, `ChatResponse`, …), `LlmClient` Protocol, errors. The only import for other modules |
| `service.py` | `LlmConfig`, `build_llm_client(config)`, response cache |
| `providers/openai_compat.py` | OpenAI-compatible chat completions (optional: Groq, llama-server); retries, timeouts, `Retry-After` |
| `providers/anthropic.py` | Claude via the official `anthropic` SDK (Messages API); the SDK does the retries |
| `mock.py` | `MockLlmClient`, answers by `request.purpose` |

Configuration (read by `core/settings.py` and passed in as `LlmConfig`):

| Variable | Values | Notes |
|---|---|---|
| `LLM_PROVIDER` | `anthropic` (project setting), `mock` (code default, tests and CI), `groq`, `openai_compat` | `openai_compat` = any OpenAI-compatible server, e.g. a local llama-server |
| `LLM_MODEL` | pinned model id | required except for `mock` and `anthropic` (defaults to `claude-haiku-5-5`); no "latest" aliases |
| `ANTHROPIC_API_KEY` | secret | for `anthropic`; passed in as `LlmConfig.api_key` |
| `GROQ_API_KEY` | secret | for `groq` only; only the adapter reads it |
| `LLM_EFFORT` | `low` (default), `medium`, `high` | `anthropic` only; part of the cache key. `temperature` is ignored for Claude (Haiku 5.5 rejects non-default sampling params) |
| `LLM_BASE_URL` | URL | overrides the provider default; required for `openai_compat` |
| `LLM_TIMEOUT_S`, `LLM_MAX_RETRIES` | `20`, `2` | retries on timeouts, 408/409/429/5xx with backoff |
| `LLM_CACHE` | `off`, `read_write`, `read_only` | `read_only` raises `LlmCacheMiss` instead of calling the network (CI, reported experiments) |
| `LLM_CACHE_DIR` | `eval/cache/llm` | git-ignored |

Switching provider: if it speaks the OpenAI chat-completions format, change the config only. Otherwise add one class in `providers/` and one entry in `service.PROVIDERS`.

Example:

```python
from app.modules.llm.interface import ChatRequest, Message
from app.modules.llm.service import LlmConfig, build_llm_client

llm = build_llm_client(LlmConfig(provider="anthropic", api_key=key, cache="read_write"))
reply = llm.chat(ChatRequest(purpose="rag.generate", messages=[Message(role="user", content="...")]))
```
