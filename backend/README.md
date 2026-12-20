# backend

FastAPI modular monolith. Set up by AMA-28 (backend skeleton) after the API contract (AMA-17) and ERD (AMA-18).

## Run the tests

```bash
cd backend
uv run pytest        # offline: no network, no API key
uv run ruff check . && uv run ruff format --check .
```

## Modules so far

### `app/modules/llm` (AMA-29)

Provider-agnostic chat and tool-calling client (ADR-0005, module-interfaces.md §8). The project LLM is **Claude Haiku 5.5** (`LLM_PROVIDER=anthropic`, `claude-haiku-5-5`, chosen 2026-12-18); the OpenAI-compatible provider (Groq, a local llama-server) stays as an option.

| File | Content |
|---|---|
| `interface.py` | DTOs (`ChatRequest`, `ChatResponse`, …), `LlmClient` Protocol, errors. The only import for other modules |
| `service.py` | `LlmConfig`, `build_llm_client(config)`, response cache |
| `providers/openai_compat.py` | OpenAI-compatible chat completions (optional: Groq, llama-server); retries, timeouts, `Retry-After` |
| `providers/anthropic.py` | Claude via the official `anthropic` SDK (Messages API); the SDK does the retries |
| `mock.py` | `MockLlmClient`, answers by `request.purpose` |

Configuration (read by `core/settings.py` in AMA-28 and passed in as `LlmConfig`):

| Variable | Values | Notes |
|---|---|---|
| `LLM_PROVIDER` | `anthropic` (project setting), `mock` (code default, tests and CI), `groq`, `openai_compat` | `openai_compat` = any OpenAI-compatible server, e.g. a local llama-server |
| `LLM_MODEL` | pinned model id | required except for `mock` and `anthropic` (defaults to `claude-haiku-5-5`); no "latest" aliases |
| `ANTHROPIC_API_KEY` | secret | for `anthropic`; passed in as `LlmConfig.api_key` |
| `GROQ_API_KEY` | secret | for `groq` only; only the adapter reads it |
| `LLM_EFFORT` | `low` (default), `medium`, `high` | `anthropic` only; part of the cache key. `temperature` is ignored for Claude (Haiku 5.5 rejects non-default sampling params) |
| `LLM_BASE_URL` | URL | overrides the provider default; required for `openai_compat` |
| `LLM_TIMEOUT_S`, `LLM_MAX_RETRIES` | `20`, `2` | retries on timeouts, 408/409/429/5xx with backoff |
| `LLM_CACHE` | `off`, `read_write`, `read_only` | `read_only` raises `LlmCacheMiss` instead of calling the network (CI, reported experiments) |
| `LLM_CACHE_DIR` | `eval/cache/llm` | git-ignored |

Switching provider: if it speaks the OpenAI chat-completions format, change the config only. Otherwise add one class in `providers/` and one entry in `service.PROVIDERS`.

Example:

```python
from app.modules.llm.interface import ChatRequest, Message
from app.modules.llm.service import LlmConfig, build_llm_client

llm = build_llm_client(LlmConfig(provider="anthropic", api_key=key, cache="read_write"))
reply = llm.chat(ChatRequest(purpose="rag.generate", messages=[Message(role="user", content="...")]))
```
