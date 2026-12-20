# frontend

Next.js (App Router, TypeScript) web app in Vietnamese. Set up by AMA-38. It talks only to the backend REST API (ADR-0003). The types come from [`openapi.yaml`](../docs/03-api/openapi.yaml).

## Run

| How | Command | Open |
|---|---|---|
| Whole stack (db + backend + frontend) | `cd infra && docker compose up --build` | http://localhost:3000 |
| Against the mock server only (no backend, no login) | `cd infra && FRONTEND_API_URL=http://mock-api:4010 FRONTEND_API_MOCK=1 docker compose --profile mock up --build frontend mock-api` | http://localhost:3000 |
| Without Docker | `cd frontend && npm ci && npm run dev` (backend on :8000; set `API_URL` for another one) | http://localhost:3000 |

The browser calls `/api/v1/*` on the frontend's own origin. The Next.js server proxies those calls to `API_URL` (`next.config.ts`). The `ama_session` cookie is therefore first-party, and the browser needs no CORS setup.

## Check

```bash
npm run typecheck
npm test            # Vitest + Testing Library, no backend needed
npm run build
```

After a change to `openapi.yaml`, run `npm run gen:api` to regenerate `src/lib/api-schema.d.ts`. Then `npm run typecheck` shows every place in the UI that has to follow the change.

## Screens

| Route | Content | Requirements |
|---|---|---|
| `/login` | Log in or register | FR-12 |
| `/` | Describe the problem, optionally pick the device (category, brand, model, error code, symptoms), or start from a photo | FR-01, FR-03 |
| `/sessions/[id]` | The diagnosis chat. A bar shows the FSM state. Questions come with quick-reply buttons. Each guided step shows its precautions. Safety warnings are always shown (`role="alert"`). `[c1]` markers link to the cited sources. The user can upload a photo and confirm or reject each OCR reading, or correct the device | FR-02…FR-10 |
| `/sessions/[id]/summary` | Summary for a technician: copy, download, or save as a work order | FR-11 |
| `/sessions` | History, newest first; delete one session or all | FR-12 |
| `/work-orders`, `/work-orders/[id]` | Saved work orders, with status changes and a note | FR-11 (Could) |

The account menu in the header has log out and delete account.

## Layout

```
src/
├── app/            # routes (client components)
├── components/     # Reply (warnings, step, choices, citations), StateBar, SlotPicker, PhotoUpload, Shell (header + auth guard)
├── lib/api.ts      # typed client (openapi-fetch) + ApiError with the backend's Vietnamese message
├── lib/labels.ts   # Vietnamese labels for every API enum
└── test/           # component tests and response fixtures taken from openapi.yaml
```
