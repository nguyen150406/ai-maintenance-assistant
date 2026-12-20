# API contracts (AMA-17)

| File | Content |
|---|---|
| [openapi.yaml](openapi.yaml) | External HTTP API, OpenAPI 3.1 — the frontend and the backend both conform to it |
| [module-interfaces.md](module-interfaces.md) | In-process interfaces between backend modules (agent, safety, retrieval, rag, ocr, llm) |
| `../../contracts/fixtures/modules/` | One JSON fixture per module interface example, used by `Mock*` classes |

## Check the contract

```bash
pip install pyyaml jsonschema
python contracts/check_openapi.py docs/03-api/openapi.yaml   # $ref targets + every example vs its schema
npx @redocly/cli lint docs/03-api/openapi.yaml               # OpenAPI lint (CI, AMA-32)
```

## Mock server for the frontend

```bash
npx @stoplight/prism-cli mock -p 4010 docs/03-api/openapi.yaml
curl -b "ama_session=mock" http://localhost:4010/sessions
```

- Prism answers with the examples in `openapi.yaml` (flow 1 question, flow 1 step, flow 4 block). Ask for a specific one with the header `Prefer: example=blocked`, or a specific status with `Prefer: code=409`.
- Prism checks that the `ama_session` cookie is **present**, not its value. Cookies ignore the port, so in the browser `document.cookie = "ama_session=mock"` on `localhost:3000` is enough.
- Recommended for AMA-38: call the API through a Next.js rewrite (`/api/v1/*` → `http://localhost:4010` or `:8000`), so the browser sees one origin and needs no CORS. Docker Compose gets a `mock` profile for this in AMA-31.

## Changing the contract

Contract changes need approval from every affected module owner (CONTRIBUTING.md). Change the YAML, regenerate or edit the matching fixture, and run the check above. Breaking changes bump `info.version` (minor while `0.x`).
