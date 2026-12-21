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
| `/sessions/[id]` | The diagnosis chat. A bar shows the FSM state. Questions come with quick-reply buttons. Each guided step shows its precautions. Safety warnings are always shown (`role="alert"`). `[c1]` markers link to the cited sources. The user can upload a photo and confirm or reject each OCR reading, or correct the device | FR-02…FR-10 |
| `/sessions/[id]/summary` | Summary for a technician: copy, download, or save as a work order | FR-11 |
| `/sessions` | History, newest first; delete one session or all | FR-12 |
| `/work-orders`, `/work-orders/[id]` | Saved work orders, with status changes and a note | FR-11 (Could) |

The sidebar (a drawer on phones) has "Chẩn đoán mới", the recent sessions, history, work orders and the account menu: log out, delete account.

## Look

One stylesheet, `src/app/globals.css`, with the colours as variables at the top. Rules to keep:

- **Font:** Be Vietnam Pro, drawn by Vietnamese designers, so stacked marks (ế, ậ, ỡ) stay clear of the letters. `next/font` downloads it at build time and serves it from our own origin; the browser never calls Google. Weights 400, 500, 600; line height 1.6.
- **Quiet by default:** slate text on white, no shadows, no gradients. An answer has no card; the one panel is the step to do now, which holds its warning, instruction and buttons.
- **Colour has a meaning:** the palette is "Home Services" of [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill). Blue = the brand, whatever can be pressed, the user's message; amber = safety warning, red = stop, green = fixed. Orange appears only inside the drum mark, so it is never mistaken for a warning. Text needs a contrast of at least 4.5:1.
- **The drum** (washing-machine door) is the assistant's mark. It turns while an answer is prepared, and only then.
- Icons come from `lucide-react`. Motion is 150–250 ms and off when the system asks for reduced motion.

## Layout

```
src/
├── app/            # routes (client components)
├── components/     # Shell (sidebar + auth guard), Composer (message box), Reply (warnings, step, choices, sources),
│                   # Thinking, StateBar, SlotPicker, PhotoUpload, icons (device icons, the drum mark)
├── lib/api.ts      # typed client (openapi-fetch) + ApiError with the backend's Vietnamese message
├── lib/labels.ts   # Vietnamese labels for every API enum
└── test/           # component tests and response fixtures taken from openapi.yaml
```
