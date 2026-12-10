# ADR-0002: FastAPI backend

- **Status:** Proposed
- **Date:** 2026-11-29
- **Jira:** AMA-16

## Context

The IR and AI ecosystem (tokenisers, BM25, sentence-transformers, rerankers, OCR, evaluation tools such as `ir_measures` / `pytrec_eval`) is Python. The API must be described by OpenAPI so that the frontend can develop against a mock server (AMA-17).

## Options considered

1. **FastAPI + Pydantic v2:** typed request and response models, OpenAPI generated automatically, async support, small footprint. The team already uses Python.
2. **Django + DRF:** batteries included (admin, auth). Heavier, and OpenAPI needs extra tooling. Most of the batteries are not needed.
3. **Node.js (NestJS/Express):** one language with the frontend, but the AI modules would then need a Python service anyway. That contradicts ADR-0001.

## Decision

FastAPI with Pydantic v2, SQLAlchemy 2 and Alembic, on Python 3.11. Routers stay thin: validate, then call one service. Module DTOs are checked against `contracts/schemas` in contract tests.

## Consequences

- One language for the app and every AI module and experiment.
- `openapi.yaml` is written contract-first (AMA-17). CI compares it with the schema FastAPI generates, so the two cannot drift apart.
- Auth and admin must be built by us. This is acceptable because auth is minimal (requirements §4) and there is no admin UI.
