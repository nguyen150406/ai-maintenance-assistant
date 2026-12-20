# System Design

- **Jira:** AMA-16 (M06.1) · **Owner:** Member 3 · **Reviewers:** Member 1, Member 2 · **Status:** Draft for review
- **Depends on:** [requirements.md](../01-product/requirements.md) (AMA-20)
- **Feeds:** API contracts and mocks (AMA-17), ERD (AMA-18), KB architecture (AMA-24), RAG design (AMA-13), agent design (AMA-14, AMA-27), backend skeleton (AMA-28), LLM adapter (AMA-29), dev environment (AMA-31), CI (AMA-32)
- **Decisions:** [ADR-0001](../adr/0001-modular-monolith.md) … [ADR-0006](../adr/0006-local-models-behind-adapters.md)

Endpoint paths, payload fields and table names in this document are **indicative**. AMA-17 (OpenAPI, module interfaces) and AMA-18 (ERD) own the final versions; if they differ, those documents win and this one is updated.

## 1. Overview

The system is one **Next.js** web app, one **FastAPI** backend built as a modular monolith, and one **PostgreSQL + pgvector** database. The backend runs all AI modules in-process:
- query understanding, retrieval, reranking, grounded generation;
- the FSM-controlled diagnostic agent;
- the rule-based Safety Gate;
- OCR.

Only the LLM is an external call, made through a provider-agnostic adapter. The LLM is **Claude Haiku 5.5** (`claude-haiku-5-5`, Anthropic API, chosen 2026-12-18; Groq was the early candidate). The same model also reranks the top retrieved sections and, since 2026-12-20, reads photos for OCR (vision). Embedding and cross-encoder reranker models run locally on CPU behind adapters.

Two **offline tools** reuse the same Python packages without going through HTTP:
- the **KB pipeline** (ingest → extract → chunk → index);
- the **evaluation harness**.

Every number in an experiment is therefore produced by exactly the code the demo runs.

```mermaid
flowchart LR
  U([User / browser]) --> FE[Next.js frontend<br/>Vietnamese UI]
  FE -->|REST JSON /api/v1| API

  subgraph BE[FastAPI backend - one process]
    API[api routers] --> APP[app services<br/>auth · devices · sessions · work_orders]
    APP --> AG[agent + FSM]
    AG --> SAF[safety gate<br/>rules only]
    AG --> RET[retrieval<br/>QU · lexical · dense · fusion · rerank]
    AG --> RAG[rag<br/>grounded generation · abstention]
    APP --> OCR[ocr]
    RET --> KB[kb read API]
    RAG --> LLMA[llm adapter]
    AG --> LLMA
  end

  APP --> DB[(PostgreSQL + pgvector<br/>public schema: app · kb schema)]
  KB --> DB
  KB --> IDX[/lexical index files<br/>versioned/]
  OCR --> UP[/uploads volume/]
  LLMA -->|HTTPS| LLM[(LLM provider<br/>Claude Haiku 5.5)]
  RET -. local CPU .-> M[/embedding + reranker models/]
  OCR --> LLMA

  subgraph OFF[Offline tools - same packages]
    PIPE[KB pipeline CLI<br/>data/ → kb] --> KB
    EVAL[eval harness CLI<br/>eval/] --> RET
    EVAL --> RAG
    EVAL --> AG
  end
```

**Design principles**
1. **The LLM proposes; the FSM and the Safety Gate decide.** The LLM never changes state, never chooses a step that was not retrieved, and is not needed for safety decisions.
2. **Contracts before code.** Modules talk through typed interfaces backed by JSON Schemas in `contracts/`. Every module ships a mock that returns the contract fixtures, so work can run in parallel.
3. **One code path for demo and experiments.** The eval harness calls the same retrieval, rag and agent services as the API, with the same config and a deterministic LLM cache.
4. **Lean outside the IR core.** OCR, auth, UI and deployment do the minimum the MVP needs (requirements §2a).

## 2. Backend modules and boundaries

Owners are roles from the backlog conventions: M1 = data/KB, lexical; M2 = dense, rerank, agent, OCR, safety; M3 = query understanding, fusion, generation, app.

| Module | Responsibility | Owner | Owns tables / files | Interface doc |
|---|---|---|---|---|
| `auth` | Register, log in, log out (email + password, Argon2 hash); current-user dependency | M3 | `users` | openapi.yaml |
| `devices` | Read-only catalogue: categories, brands, models, symptoms, error codes, loaded from the KB vocabularies. Serves pick-lists and slot validation | M3 | none (reads `kb` vocab) | openapi.yaml |
| `sessions` | Diagnostic session lifecycle: create, post a turn, history, delete. Persists turns, FSM state, retrieval traces and safety decisions. **Single entry point to the agent** | M3 | `diagnostic_sessions`, `session_turns`, `retrieval_traces`, `uploads` | openapi.yaml |
| `work_orders` | Escalation summary (Should); saved work order with status (Could, FR-11) | M3 | `work_orders` | openapi.yaml |
| `ocr` | Image → brand / model / error code candidates with confidence and `needs_user_confirmation` | M2 | uploaded files (via `sessions`) | module-interfaces.md, ocr-design.md |
| `kb` | Read API over sources, sections, chunks, vectors and vocabularies; index versioning. Write side used only by the offline pipeline | M1 | `kb.*` tables, lexical index files | data-knowledge-base.md |
| `retrieval` | Query understanding (entities, filters, rewrite, cross-lingual), lexical retrieval, dense retrieval, fusion (RRF), cross-encoder rerank. Returns ranked **sections** with scores and a trace | M1 (facade, lexical) · M2 (dense, rerank) · M3 (QU, fusion) | none | module-interfaces.md, rag-design.md |
| `rag` | Grounded answer and step generation with citations; citation validation; abstention when evidence is insufficient | M3 | none | module-interfaces.md, rag-design.md |
| `agent` | One diagnostic agent: runs the FSM, calls tools (retrieval, rag, safety), asks clarifying questions, corrective retrieval (≤ 2 rounds) | M2 | none (state persisted by `sessions`) | agent-design.md |
| `safety` | Deterministic Safety Gate: checks user input, FSM transitions and proposed steps. Returns `ALLOW / ALLOW_WITH_WARNING / BLOCK / ESCALATE` with rule IDs. **No LLM dependency** | M2 | `rules.yaml` (versioned in git) | safety-policy.md |
| `llm` | Provider-agnostic chat and tool-calling adapter: retries, timeouts, rate limits, response cache, mock provider | M3 | LLM cache (`eval/cache/`, git-ignored) | module-interfaces.md |
| `core` (shared kernel) | Settings, DB engine/session, logging, error types, request IDs. Contains no business logic | M3 | — | this document |

### 2.1 Dependency rules

```mermaid
flowchart TD
  api[api routers] --> auth & devices & sessions & work_orders
  sessions --> agent & ocr
  work_orders --> sessions
  agent --> safety & retrieval & rag & llm
  ocr --> llm
  rag --> llm
  retrieval --> kb
  retrieval -. rewrite + LLM rerank .-> llm
  devices --> kb
  safety --> kb
```

1. Modules import each other **only through `modules/<name>/interface.py`**, which holds Protocols and Pydantic DTOs. Importing another module's `service.py`, `repository.py` or tables is forbidden. CI enforces this with `import-linter` contracts (AMA-32).
2. **No cross-module database access.** A module reads or writes only its own tables. Shared identifiers are the natural keys from data-knowledge-base.md §A3 (`model_id`, `section_id`, …), not foreign keys into another module's tables.
3. The graph above is acyclic. `safety` depends only on `kb` vocabularies (symptom hazard hints, card `escalate_if`), never on `llm`, `retrieval` or `agent`.
4. Only `sessions` calls `agent`. Only `agent` decides FSM transitions. Only `rag` writes text that is shown as a technical step, and only from retrieved sections.
5. Each module provides a `mock.py` implementation of its interface that returns `contracts/fixtures`. Which implementation is used is chosen by config (§5, `MOCK_MODULES`).

### 2.2 Module layout (backend)

```
backend/
├── app/
│   ├── main.py                 # FastAPI app factory, router registration, DI wiring
│   ├── core/                   # settings, db, logging, errors, request id
│   ├── api/v1/                 # thin routers: validation + call one service
│   └── modules/
│       └── <module>/
│           ├── interface.py    # Protocol + DTOs (the only public surface)
│           ├── service.py      # real implementation
│           ├── mock.py         # fixture-backed implementation
│           ├── repository.py   # own tables only (if any)
│           └── tests/
├── migrations/                 # Alembic
└── pyproject.toml
```

Modules: `auth`, `devices`, `sessions`, `work_orders`, `ocr`, `kb`, `retrieval`, `rag`, `agent`, `safety`, `llm`. This adds `auth` (FR-12) and `rag` (FR-07, FR-08) to the backlog layout. The `rag` scope already exists in CONTRIBUTING.md.

### 2.3 Repository layout (confirms the README proposal)

| Path | Content | Notes |
|---|---|---|
| `backend/` | FastAPI modular monolith (§2.2) | AMA-28 |
| `frontend/` | Next.js app (App Router, TypeScript); API client generated from `openapi.yaml` | AMA-38 |
| `contracts/` | JSON Schemas + fixtures; the source of truth for module DTOs and mocks | AMA-11, AMA-17 |
| `data/` | Registry, vocabularies, cards, section metadata, pipeline CLI; `raw/`, `interim/`, `processed/` git-ignored | AMA-23, AMA-25 |
| `eval/` | Harness CLI, configs, qrels, notebooks, `results/` | AMA-30, AMA-62 |
| `infra/` | `docker-compose.yml`, `.env.example`, seed scripts | AMA-31 |
| `docs/` | Planning, product, architecture, API, AI design, evaluation, ADRs | — |

## 3. Technology choices

| Concern | Choice | ADR |
|---|---|---|
| Architecture style | Modular monolith, one backend process | [ADR-0001](../adr/0001-modular-monolith.md) |
| Backend | Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2 + Alembic | [ADR-0002](../adr/0002-fastapi-backend.md) |
| Frontend | Next.js (App Router, TypeScript), API client generated from OpenAPI | [ADR-0003](../adr/0003-nextjs-frontend.md) |
| Database and vectors | PostgreSQL 16 + pgvector; lexical index as versioned files | [ADR-0004](../adr/0004-postgresql-pgvector.md) |
| LLM | Provider-agnostic adapter; Claude Haiku 5.5 (`claude-haiku-5-5`) chosen 2026-12-18; model names pinned in config | [ADR-0005](../adr/0005-llm-provider-adapter.md) |
| Embeddings, reranker, OCR | Embedder `intfloat/multilingual-e5-small` and cross-encoder reranker (mMiniLM, top 50) run locally on CPU behind adapters; the top 20 are reranked again by Claude Haiku 5.5 (current-best `k6-haiku-n20`). OCR uses Claude Haiku 5.5 vision (AMA-26, decided 2026-12-20) | [ADR-0006](../adr/0006-local-models-behind-adapters.md) |
| Packaging and tooling | `uv` + `ruff` + `pytest` (Python); `pnpm` + `eslint` + `prettier` (TypeScript) | decided in AMA-31 / AMA-32 |

All ADRs are **Proposed**. They become **Accepted** when this PR is approved by M1 and M2.

## 4. Data flow and persistence

### 4.1 What is stored where

| Data | Store | Written by | Retention / versioning |
|---|---|---|---|
| Users (email, password hash) | PostgreSQL `public` schema (app tables) | `auth` | until the user deletes the account |
| Sessions, turns, FSM state, slots (category, brand, model, error code, symptoms) | `public` schema | `sessions` | deleted with the session (FR-12) |
| Retrieval trace per turn (query, rewritten query, filters, top-k `section_id` with scores per stage, index version) | `public` schema | `sessions` (from the agent result) | deleted with the session. Kept for error analysis (AMA-58) and RQ5 |
| Safety decisions (rule ID, decision, input hash) | `public` schema, `audit_log` | `sessions` (from the safety result) | kept anonymised after session delete (NFR-01 needs every decision logged) |
| Escalation summaries, work orders | `public` schema | `work_orders` | work orders are Could |
| Uploaded photos | `uploads` volume (`UPLOAD_DIR`); DB row stores path and hash | `sessions` | deleted with the session or after 30 days (NFR-04) |
| Sources, sections, chunks, embeddings (`vector`), vocabularies, cards | PostgreSQL `kb` schema | offline KB pipeline only | tagged with `index_version`; old versions kept while referenced |
| Lexical (BM25) index | files under `data/indexes/<index_version>/` (git-ignored) | offline KB pipeline | rebuilt deterministically from `kb` + tokenizer config |
| Raw manuals and extracted text | `data/raw/`, `data/interim/` (git-ignored) | collectors | never committed (NFR-07) |
| Registry, vocab, cards, section metadata | git (`data/`) | M1 + team | reviewed via PR |
| LLM response cache | `eval/cache/` (git-ignored) | `llm` adapter | key = hash(provider, model, prompt, params); makes eval reruns deterministic |
| Experiment runs and tables | `eval/results/` (git) | eval harness | stored with config hash, index version, model versions |

The app tables (`public` schema, database-erd.md) and the `kb` schema share **natural keys only**. Sessions and citations store `section_id`, `model_id`, etc. as text, so a citation stays valid across KB rebuilds (data-knowledge-base.md D1, A2). The detailed tables are owned by AMA-18 (app) and AMA-24 (kb).

### 4.2 One diagnostic turn (online)

1. `sessions` loads the session (FSM state + slots) and calls `agent.handle_turn(session_state, user_message | confirmed_slots)`.
2. `agent` calls `safety.check_input`. On `BLOCK` or `ESCALATE` it goes straight to the terminal state; the LLM is never called.
3. Depending on the FSM state, `agent` calls:
   - `retrieval.search(query, filters)`: query understanding → lexical + dense → RRF → rerank → top-k sections with trace;
   - `rag.generate(...)`: steps with citations, or an abstention;
   - a clarifying question.
4. Every proposed step goes through `safety.check_step`. Technician-only or hazardous steps are removed or turned into an escalation (data-knowledge-base.md A4.4).
5. `agent` returns `TurnResult` (new state, message, steps with citations, retrieval trace, safety decisions, degraded flags).
6. `sessions` persists everything in **one transaction** and returns the response.

Turns are **synchronous** request/response in the MVP (NFR-06: ≤ 10 s p95). Streaming (SSE) is a Could item, added only if latency hurts the demo.

### 4.3 Offline flows

- **KB build:** `uv run python -m pipeline build` in `data/` (config `data/configs/kb.yaml`) registers sources → extracts sections (stable IDs) → chunks (strategy from config, RQ4) → embeds → writes the lexical index and vectors under a new `index_version`; `pipeline load-db` copies that version into the `kb` schema (ADR-0007).
- **Evaluation:** `uv run python -m pipeline eval --version <index_version> --system ../eval/systems/<name>.yaml` (eval/README.md) loads a fixed `index_version`, calls `retrieval` / `rag` / `agent` in-process, writes TREC runs and metric tables to `eval/results/`. The LLM cache and fixed seeds make reruns identical (NFR-05).

### 4.4 Latency budget (NFR-06, laptop CPU)

| Stage | Budget p95 |
|---|---|
| Query understanding (rules + vocab; LLM rewrite only when the FSM asks) | 0.1 s |
| Lexical retrieval | 0.1 s |
| Dense: query embedding + pgvector search | 0.4 s |
| RRF fusion | < 0.01 s |
| Cross-encoder rerank (mMiniLM, top 50) | 1.2 s |
| **Retrieval total (no LLM)** | **≤ 2 s** |
| LLM listwise rerank of the top 20 (Haiku, current-best `k6-haiku-n20`) | outside the 2 s budget: the owner chose it over the budget (2026-12-18) |
| Safety checks | 0.05 s |
| LLM generation (Claude Haiku 5.5) | ≤ 6 s |
| **Turn total** | **≤ 10 s** |

If reranking breaks the budget, the reranker depth (top-k) is reduced in config. RQ3 reports the latency trade-off.

## 5. Configuration and secrets

- All configuration comes from **environment variables** read by one Pydantic `Settings` class in `app/core/settings.py`. Other modules receive config by injection and never read `os.environ` themselves.
- `infra/.env.example` lists every variable with a safe default. The real `.env` is git-ignored. CI runs secret scanning (AMA-32).
- Model names and versions are pinned in config and recorded in every eval result.

| Variable | Example | Purpose |
|---|---|---|
| `APP_ENV` | `dev` / `test` / `demo` | environment profile |
| `DATABASE_URL` | `postgresql+psycopg://ama:ama@db:5432/ama` | database |
| `AUTH_SECRET` | *(secret)* | signs the session token |
| `CORS_ORIGINS` | `http://localhost:3000` | frontend origin |
| `LLM_PROVIDER` | `anthropic` / `openai_compat` / `mock` | adapter selection (ADR-0005) |
| `LLM_MODEL` | pinned model id | no "latest" aliases |
| `ANTHROPIC_API_KEY` | *(secret)* | only read by the LLM adapter |
| `LLM_TIMEOUT_S`, `LLM_MAX_RETRIES` | `20`, `2` | resilience |
| `LLM_CACHE` | `off` / `read_write` / `read_only` | `read_only` in CI and for reported experiments |
| `EMBEDDING_MODEL`, `RERANKER_MODEL` | pinned HF ids | chosen in AMA-37 / AMA-67 |
| `RERANK_TOP_K` | `20` | latency knob |
| `OCR_ENGINE` | `mock` / engine id | Claude Haiku 5.5 vision, chosen in AMA-26 |
| `INDEX_VERSION` | `kb-2026-12-10-a` | which KB build the API serves |
| `UPLOAD_DIR`, `UPLOAD_RETENTION_DAYS`, `UPLOAD_MAX_MB` | `/data/uploads`, `30`, `8` | NFR-04 |
| `MOCK_MODULES` | `ocr,agent` | modules served by `mock.py` (parallel development) |
| `NEXT_PUBLIC_API_BASE_URL` | `http://localhost:8000/api/v1` | frontend |

## 6. Deployment view

```mermaid
flowchart LR
  subgraph compose[Docker Compose - infra/docker-compose.yml]
    fe[frontend<br/>Next.js :3000]
    be[backend<br/>uvicorn :8000]
    db[(db<br/>pgvector/pgvector:pg16 :5432)]
    mock[mock-api<br/>OpenAPI mock :4010<br/>profile: mock]
  end
  fe --> be --> db
  fe -. profile mock .-> mock
  be --- v1[(volume pgdata)]
  be --- v2[(volume uploads)]
  be --- v3[(volume models<br/>HF cache)]
  be --- v4[(bind data/indexes)]
  be -->|HTTPS| llm[(LLM provider<br/>Anthropic API)]
```

| Profile | Command | Use |
|---|---|---|
| full (default) | `docker compose up` | full stack locally. `MOCK_MODULES` can still mock AI modules that are not ready |
| mock | `docker compose --profile mock up frontend mock-api` | frontend development against `openapi.yaml` only (AMA-17, AMA-38) |
| test | `docker compose run --rm backend pytest` | same image as CI; `LLM_PROVIDER=mock`, `LLM_CACHE=read_only` |

- **Seed data:** `infra/seed` loads the vocabularies and fixture cards from `contracts/fixtures`, so a clean clone gives a working demo without copyrighted files (AMA-31 acceptance criterion).
- **Demo (optional, AMA-59):** the same Compose file on one VM with `APP_ENV=demo` and HTTPS terminated by a reverse proxy. No Kubernetes, no managed services.

## 7. Error handling and degraded modes

Errors use one JSON shape (`code`, `message`, `request_id`, `details`), defined in AMA-17. Degraded responses still return `200`. They carry `degraded: [...]` flags, which the UI shows as a short notice and the logs record.

| Failure | Detection | Behaviour | Never |
|---|---|---|---|
| LLM timeout, 5xx or rate limit | adapter: timeout, retries with backoff (`LLM_MAX_RETRIES`) | **Evidence-only mode:** show the top retrieved sections and the matching repair-card steps verbatim with citations, no generated text. Flag `llm_unavailable` | invent steps; skip the Safety Gate |
| LLM output fails validation (missing or invalid citation, step not in evidence) | `rag` citation validator | regenerate once; then drop the uncited steps; if nothing is left → abstain (FR-08) | show an uncited technical step (NFR-02) |
| Weak or conflicting evidence | `rag` sufficiency check | corrective retrieval (≤ 2 rounds, FR-06) → clarifying question → abstain or escalate | guess |
| Dense model or pgvector unavailable | exception at query time or startup health check | lexical-only retrieval; flag `dense_unavailable` | fail the turn |
| Reranker unavailable or too slow | exception / time budget | return fused ranking without rerank; flag `rerank_skipped` | — |
| OCR failure or low confidence | `ocr` result `status` / `needs_user_confirmation` | ask the user to confirm, or to type the code / model (FR-03) | use an unconfirmed OCR value as a filter |
| Safety Gate error | exception in `safety` | **fail closed:** treat the turn as `ESCALATE` with a generic safety message | continue without a safety decision |
| Database unavailable | connection error | `503` with `request_id`; nothing partially saved | — |
| Invalid FSM transition | agent guard | rejected, logged, session stays in its current state | silently change state |

**Health endpoints:** `GET /health/live` (process up) and `GET /health/ready` (DB reachable, index version loaded, models loaded, LLM adapter configured). `ready` lists which modules are degraded or mocked.

**Observability:** structured JSON logs to stdout with `request_id`, `session_id`, `turn_id`, `fsm_state` and stage latencies. No message text or photos are logged at `INFO`.

## 8. Security checklist (completed by AMA-52)

Baseline decisions now; implementation and verification in AMA-52 (optional, lean).

- [ ] **Input validation:** Pydantic models on every request; message length limit; upload type sniffing (JPEG/PNG only) and size limit (`UPLOAD_MAX_MB`).
- [ ] **Safe uploads:** random file names outside the web root; never served directly; EXIF stripped; deleted with the session or after 30 days. OCR sends the photo to the Anthropic API, so the upload screen tells the user the photo leaves the device before it is sent.
- [ ] **AuthN/AuthZ for demo:** email + password, Argon2id hash; session token in an `HttpOnly`, `SameSite=Lax` cookie; every session query is filtered by `user_id`; rate limit on login.
- [ ] **Audit log:** every safety decision and every escalation recorded with rule ID (NFR-01).
- [ ] **Secrets management:** env vars only, `.env` git-ignored, CI secret scanning, the LLM key only read by the adapter.
- [ ] **Prompt-injection hygiene:** retrieved text and user text are passed to the LLM as data, not instructions; the LLM cannot change FSM state or safety decisions (principle 1).

## 9. Open points for reviewers

1. **Retrieval facade owner** (M1) and the split of the internal stages between M1, M2 and M3: agree in AMA-13.
2. ~~**Lexical index storage:** this document proposes versioned files (e.g. `bm25s` / Pyserini) instead of PostgreSQL full-text search, which has no Vietnamese word segmentation. To be confirmed in AMA-24.~~ Answered by [ADR-0007](../adr/0007-knowledge-storage.md): `bm25s` files per index version.
3. ~~**Session token format** (server-side session row vs signed token): decide in AMA-17.~~ Answered by AMA-17: an opaque token in the `ama_session` cookie, stored as a sha256 in `auth_tokens` (database-erd.md).
4. Whether `retrieval` may call the LLM for query rewriting outside the agent loop (RQ2). The default here is: only when the agent asks for it.
