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

Developer setup (Docker Compose) will be added by AMA-31.
