# System Design

- **Jira:** AMA-16 · **Owner:** Member 3 · **Reviewers:** Member 1, Member 2 · **Status:** Draft

> Fill each section, then delete the `> TODO` lines.

## 1. Overview
> TODO: One paragraph + component diagram.

```mermaid
flowchart LR
  U[User / Browser] --> FE[Next.js frontend]
  FE -->|REST /api| BE[FastAPI backend - modular monolith]
  BE --> DB[(PostgreSQL + pgvector)]
  BE --> LLM[LLM provider via adapter - Groq baseline]
  BE --> OCR[OCR / VLM runtime]
```

## 2. Backend modules and boundaries
| Module | Responsibility | Owner | Interface doc |
|---|---|---|---|
| devices | > TODO | Member 3 | openapi.yaml |
| sessions | > TODO | Member 3 | openapi.yaml |
| ocr | > TODO | Member 2 | module-interfaces.md |
| kb | > TODO | Member 1 | data-knowledge-base.md |
| retrieval | > TODO | Member 1 | module-interfaces.md |
| agent (+ FSM) | > TODO | Member 2 | agent-design.md |
| safety | > TODO | Member 2 | safety-policy.md |
| llm | > TODO | Member 3 | module-interfaces.md |
| work_orders | > TODO | Member 3 | openapi.yaml |

Rule: modules talk to each other only through their interfaces; no cross-module database access.

## 3. Technology choices
Record each as an ADR in `docs/adr/` (copy `0000-template.md`):
- [ ] ADR-0001 Modular monolith instead of microservices
- [ ] ADR-0002 FastAPI backend
- [ ] ADR-0003 Next.js frontend
- [ ] ADR-0004 PostgreSQL + pgvector
- [ ] ADR-0005 Provider-agnostic LLM adapter (Groq baseline)

## 4. Data flow and persistence
> TODO: What is stored where (app data, KB chunks/vectors, uploaded images, logs).

## 5. Configuration and secrets
> TODO: env vars, `.env.example`, no secrets in git.

## 6. Deployment view
> TODO: Docker Compose services for local and demo environments.

## 7. Error handling and degraded modes
> TODO: What happens when OCR / LLM / retrieval is unavailable.

## 8. Security checklist (filled later by AMA-52)
- [ ] Input validation · [ ] Safe uploads · [ ] AuthN/AuthZ for demo · [ ] Audit log · [ ] Secrets management
