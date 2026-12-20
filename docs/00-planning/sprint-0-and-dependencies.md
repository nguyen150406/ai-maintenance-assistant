# Sprint 0 Plan & Dependency Map (v0.2, IR-focused)

> Status: **Sprint 0** (Jira sprint id 1, closed 2026-12-11; Sprint 1 followed) held AMA-10, 11, 14, 15, 16, 19, 20, 21, 22. No dates are planned beyond the sprint itself.
> v0.2 adds the IR pipeline Tasks (AMA-61 … AMA-67) to the dependency map. See `backlog.md` → Conventions for the IR focus and RQ1–RQ7.

## 1. Dependency map

```mermaid
flowchart LR
  REQ[M08.1 Requirements] --> SCOPE[M01.1 Device coverage]
  REQ --> ARCH[M06.1 Architecture]
  REQ --> FSM[M05.2 FSM spec]
  REQ --> SAFE[M05.3 Safety policy]
  REQ --> EVP[M07.1 Evaluation plan]
  SCOPE --> SCHEMA[M01.3 Data schema]
  SCHEMA --> OCRC[M03.2 OCR contract]
  SCHEMA --> RAGC[M04.1 Retrieval contract]
  SCHEMA <--> ERD[M06.3 ERD]
  FSM --> ERD
  OCRC --> API[M06.2 API + module interfaces + mocks]
  RAGC --> API
  FSM --> API
  ARCH --> API
  ARCH --> REPO[M08.2 Repo] --> GIT[M08.3 Git workflow] --> CI[M08.5 CI]

  API --> BE[M06.4 Backend skeleton]
  API --> FE[M06.6 Frontend vs mock server]
  SCOPE --> SRC[M01.2 Sources] --> ING[M02.2 Ingestion] --> CHK[M02.3 Chunking] --> IDX[M02.4 Index]
  SPIKE[M04.11 Team retrieval spike] --> TXT[M04.7 VI/EN text processing]
  SPIKE --> TC
  CHK --> TXT --> RET[M04.3 Lexical BM25/TF-IDF]
  IDX --> RET
  IDX --> DEN[M04.8 Dense retrieval]
  RAGC --> QU[M04.9 Query understanding]
  RET --> HYB[M04.4 Hybrid fusion]
  DEN --> HYB
  HYB --> RR[M04.10 Cross-encoder rerank]
  QU --> HYB
  RR --> GEN[M04.5 Grounded generation]
  EVP --> TC[M07.10 IR test collection + qrels] --> RX[M07.3 Retrieval experiments RQ1–RQ4]
  EVP --> BENCH[M01.5 OCR/diagnosis/safety benchmark] --> EXP[M07.x Other experiments]
  OCRC --> OCR[M03.3/M03.4 OCR impl]
  SAFE --> GATE[M05.4 Safety Gate]
  FSM --> FSME[M05.5 FSM engine]
  GEN --> AGENT[M05.6 Agent tools]
  AGENT --> IR[M05.7 Agentic interactive retrieval]
  QU --> IR
  RR --> IR
  OCR --> AGENT
  GATE --> AGENT
  FSME --> AGENT
  AGENT --> INT[M06.7 Integration]
  BE --> INT
  FE --> INT
```

**Critical path (IR core):** M08.1 → M01.1 → M01.2 → M02.2 → M02.3 → M02.4 → M04.3 / M04.8 → M04.4 → M04.10 → M04.5 → M05.6 → M05.7 → M07.5.
**Evaluation path (in parallel):** M07.1 → M07.10 (test collection, qrels) → M07.3. The test collection needs stable chunk IDs (M02.3) and first systems for pooling (M04.11, then M04.3/M04.8).
The data pipeline is still the longest chain, so M01.2 (document collection) should start as soon as M01.1 is agreed. The team spike (M04.11) uses an ad-hoc sample and does not wait for it.

**How parallel work is unblocked:**

| Blocking link | Unblocked by |
|---|---|
| Data → KB → RAG | Agent and backend use the retrieval **fixtures** from M04.1 until M04.3 is ready |
| OCR → device identification | OCR **contract + fixtures** (M03.2); mock OCR returns success/uncertain/failure cases |
| RAG + OCR → Agent | Agent tests run with **mock tools** and a **mock LLM** (M06.5) |
| Agent + FSM + Safety → Backend | Backend exposes session APIs with a **mock agent** (M06.4) |
| API contract → Frontend/Backend | Frontend develops against an **OpenAPI mock server** (M06.2) |
| Evaluation dataset → experiments | Evaluation plan (M07.1) fixed first; harness (M07.9) built on dev split while test split is being annotated; qrels pooled from the spike systems first, then extended |
| CI → safe integration | Branch protection + CI (M08.3, M08.5) in place before feature code is merged |

## 2. Sprint 0 — Project Foundation

**In Jira:** AMA-20 (M08.1), AMA-10 (M01.1), AMA-11 (M01.3), AMA-14 (M05.2), AMA-15 (M05.3), AMA-16 (M06.1), AMA-19 (M07.1, added in v0.2), AMA-21 (M08.2), AMA-22 (M08.3). The table below is the original 13-task proposal; Tasks not in the Jira sprint move to Sprint 1.

**Sprint goal:** *The team agrees on MVP scope, architecture and all module contracts, and has a working repository/workflow, so that Sprint 1 implementation can proceed in parallel without blocking.*

Sprint 0 produces documents, contracts and repo setup only — **no OCR/RAG/Agent implementation**.

| # | Task | Owner | Why in Sprint 0 | Output |
|---|---|---|---|---|
| 1 | M08.1 Requirements & MVP scope | ALL (leader) | Everything else depends on scope | `docs/01-product/requirements.md` |
| 2 | M01.1 MVP device coverage | M1 | Drives data collection and the retrieval corpus — the critical path | `docs/01-product/device-coverage.md` |
| 3 | M01.3 Data & domain schema | M1 | Shared identifiers for OCR, RAG, ERD | Schema section + `contracts/schemas/` |
| 4 | M04.1 RAG design & retrieval contract | M1 | Agent and backend need the retrieval contract to mock | `rag-design.md` + fixtures |
| 5 | M03.2 OCR pipeline & contract | M2 | API upload flow and agent need OCR output shape | `ocr-design.md` + fixtures |
| 6 | M05.2 Diagnostic FSM spec | M2 | Session API and ERD depend on state model | FSM section of `agent-design.md` |
| 7 | M05.3 Safety policy | M2 | Safety requirements shape API, UI and FSM | `safety-policy.md` |
| 8 | M06.1 System architecture | M3 | Defines module boundaries and repo layout | `system-design.md`, sequence diagrams, ADRs |
| 9 | M06.2 API contracts, module interfaces, mocks | M3 (+M1, M2) | Enables parallel frontend/backend/AI work | `openapi.yaml`, `module-interfaces.md`, mocks |
| 10 | M06.3 Database ERD | M3 | Backend skeleton and KB storage depend on it | `database-erd.md` |
| 11 | M08.2 GitHub monorepo | M3 | Place to commit all Sprint 0 documents | Repository skeleton |
| 12 | M08.3 Git workflow & Jira integration | M3 | Must exist before any code PR | `CONTRIBUTING.md`, branch protection |
| 13 | M07.1 Evaluation protocol | ALL (lead M1) | Baselines/metrics must be fixed before optimisation; drives benchmark collection | `evaluation-plan.md` |

**Load balance (original proposal):** M1 = 3 + co-lead M07.1 · M2 = 3 · M3 = 5 (M08.2/M08.3 are small) · ALL = M08.1.
**Load balance (Jira Sprint 0):** M1 = AMA-10, AMA-11 + lead AMA-19 · M2 = AMA-14, AMA-15 · M3 = AMA-20 (lead), AMA-16 (+ AMA-21, AMA-22, mostly done) · ALL = AMA-19, review AMA-20.

**Internal order within Sprint 0:**
1. M08.1 draft + M08.2 repo (first days, so all docs go through PRs).
2. M01.1, M06.1, M05.2, M05.3 in parallel.
3. M01.3, M03.2, M04.1, M06.3 (need scope/architecture).
4. M06.2 consolidates contracts; M08.3 and M07.1 finish.

**Sprint 0 Definition of Done:** every Sprint 0 document merged to `main` via a reviewed PR; contracts have fixtures that validate against their JSON Schemas; requirements approved by all three members.

## 3. Proposed Sprint 1 candidates (not committed)

**IR core first:** M04.11 team retrieval spike (ALL), M07.10 IR test collection (start; M1 coordinates), M07.11 related work (ALL), M04.1 RAG design & retrieval contract, M04.7 text processing (M1), M07.9 evaluation harness.
**Foundation carried over:** M03.2, M06.2, M06.3 (not in the Jira Sprint 0).
**Other:** M01.2, M02.1, M02.2, M05.1, M06.4, M06.5, M08.4, M08.5; OCR (M03.1, M03.3) and frontend (M06.6) kept lean.
