# ADR-0003: Next.js frontend

- **Status:** Proposed
- **Date:** 2026-11-29
- **Jira:** AMA-16

## Context

The MVP needs a small Vietnamese web UI: login, a chat-like diagnosis screen with steps and citations, photo upload with confirmation, history, and an escalation summary. UI is kept lean (requirements §2a).

## Options considered

1. **Next.js (App Router, TypeScript):** widely documented, file-based routing, easy Docker image, good component ecosystem.
2. **Vite + React SPA:** simpler build, but routing and data fetching need extra choices.
3. **Python-only UI (Streamlit/Gradio):** fastest for a demo. But it is poor for accounts and multi-turn chat state, does not fit an OpenAPI-first contract, and looks like a prototype in the final demo.

## Decision

Next.js with TypeScript. The typed API client is generated from `docs/03-api/openapi.yaml` (e.g. `openapi-typescript`). The frontend talks only to the backend REST API, never to the database or the LLM. Server-side rendering is not required. Most screens are client components.

## Consequences

- The frontend can be built against the OpenAPI mock server (`docker compose --profile mock`) before the backend exists.
- A second language and toolchain (Node, pnpm) is added to CI (AMA-32).
- Streamlit or a notebook remains acceptable for internal experiment dashboards, but not for the product UI.
