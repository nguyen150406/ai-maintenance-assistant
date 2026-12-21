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
| `/` | Describe the problem, optionally pick the kind of device (suggested questions then appear), or start from a photo. The message is shown as a chat bubble while the first answer is prepared | FR-01, FR-03 |
| `/sessions/[id]` | The diagnosis chat, with the case file beside it (device, steps, safety notes, documents). The header shows the FSM state. Questions come with quick-reply buttons. The step to do now is one panel; finished steps fold to a line. Safety warnings are always shown (`role="alert"`). Citation markers open the source. The user can upload a photo and confirm or reject each OCR reading, or correct the device | FR-02…FR-10 |
| `/sessions/[id]/summary` | Summary for a technician: copy, download, print, share, or save as a work order | FR-11 |
| `/sessions` | History by day, newest first; search and filter; delete one session or all | FR-12 |
| `/work-orders`, `/work-orders/[id]` | Saved work orders, with status changes and a note | FR-11 (Could) |

The sidebar (it collapses to a rail on computers and is a drawer on phones) has "Chẩn đoán mới", the recent sessions, history, work orders and the account menu: colour scheme, log out, delete account.

## Look

The design system (principles, tokens, components, how to add a screen) is in [DESIGN.md](DESIGN.md). Read it before you change the UI.

`next/font` downloads the fonts at build time and serves them from our own origin, so `npm run build` needs internet access and the browser never calls Google.

## Layout

```
src/
├── app/            # routes (client components)
├── components/     # ui.tsx: reusable parts; the other files: product parts (Shell, Composer, Reply, Evidence, CasePanel, …)
├── styles/         # tokens.css (all raw values), base.css (elements), ui.css (reusable parts), app.css (screens)
├── lib/            # api.ts (typed client), labels.ts (Vietnamese labels for API enums), case.ts (steps and results
│                   # read from a session), draft.ts, preferences.ts (theme, sidebar), search.ts
└── test/           # component tests and response fixtures taken from openapi.yaml
```
