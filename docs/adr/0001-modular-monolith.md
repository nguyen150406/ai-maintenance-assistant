# ADR-0001: Modular monolith instead of microservices

- **Status:** Proposed
- **Date:** 2026-11-29
- **Jira:** AMA-16

## Context

The system has several AI parts (OCR, KB, retrieval, RAG, agent, safety, LLM adapter) and a small web application. The team has three students, a single semester, and no operations budget. The academic focus is Information Retrieval (requirements §2a). Members must still be able to work in parallel on separate parts.

## Options considered

1. **Microservices** (one service per AI module): independent deploys and languages. But it means network contracts, service discovery, distributed tracing and N Dockerfiles. Most of the effort would go into infrastructure rather than IR.
2. **Single unstructured app:** fastest start. But modules entangle, parallel work causes conflicts, and mocks are hard to swap in.
3. **Modular monolith:** one FastAPI process. Each module is a Python package with a typed `interface.py`, a mock and its own tables. Import rules are enforced in CI.

## Decision

Option 3. Modules communicate only through their `interface.py`. They never access another module's tables. Each module has a fixture-backed `mock.py`, selected by `MOCK_MODULES`. `import-linter` in CI enforces the boundaries (system-design.md §2.1).

## Consequences

- One deployable, one Compose file, simple debugging. The eval harness can import modules in-process, which keeps experiments reproducible.
- A heavy module (for example a large OCR model) shares memory and CPU with the API. Mitigations: CPU-friendly models (ADR-0006), and lazy loading of models.
- If a module ever needs to scale separately, its interface is already the seam for extracting it. That is out of scope for the MVP.
