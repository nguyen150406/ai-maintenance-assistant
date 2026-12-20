"""Adapter for OpenAI-compatible chat-completions APIs (optional provider, e.g. Groq; ADR-0005).

The only file that knows the provider wire format. Another provider with a different
API gets its own class next to this one and an entry in `service.PROVIDERS`.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from email.utils import parsedate_to_datetime

import httpx

from app.modules.llm.interface import ChatRequest, ChatResponse, LlmError, LlmUnavailable, ToolCall, Usage

RETRY_STATUS = {408, 409, 429, 500, 502, 503, 504}
MAX_BACKOFF_S = 30.0


class OpenAICompatClient:
    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        timeout_s: float = 20.0,
        max_retries: int = 2,
        http: httpx.Client | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ):
        if not api_key:
            raise LlmError("missing API key for the LLM provider")
        if not model:
            raise LlmError("LLM_MODEL must be pinned; no default model")
        self.model = model
        self.max_retries = max_retries
        self._sleep = sleep
        self._http = http or httpx.Client(base_url=base_url, timeout=timeout_s)
        self._headers = {"Authorization": f"Bearer {api_key}"}

    def chat(self, request: ChatRequest) -> ChatResponse:
        payload = self._payload(request)
        started = time.monotonic()
        for attempt in range(self.max_retries + 1):
            last = attempt == self.max_retries
            try:
                r = self._http.post("/chat/completions", json=payload, headers=self._headers)
            except httpx.TransportError as e:  # timeouts, connection errors
                if last:
                    raise LlmUnavailable(f"{type(e).__name__}") from e
                self._sleep(_backoff(attempt, None))
                continue
            if r.status_code in RETRY_STATUS:
                if last:
                    raise LlmUnavailable(f"HTTP {r.status_code}")
                self._sleep(_backoff(attempt, r.headers.get("retry-after")))
                continue
            if r.status_code >= 400:
                # Never include the API key; the body is the provider's error message.
                raise LlmError(f"HTTP {r.status_code}: {r.text[:300]}")
            return self._parse(r.json(), int((time.monotonic() - started) * 1000))
        raise AssertionError("unreachable")

    def _payload(self, req: ChatRequest) -> dict:
        p: dict = {
            "model": self.model,
            "messages": [_message(m) for m in req.messages],
            "temperature": req.temperature,
            "max_tokens": req.max_tokens,
        }
        if req.tools:
            p["tools"] = [{"type": "function", "function": t.model_dump()} for t in req.tools]
        if req.response_format == "json":
            p["response_format"] = {"type": "json_object"}
        return p

    def _parse(self, body: dict, latency_ms: int) -> ChatResponse:
        try:
            msg = body["choices"][0]["message"]
            calls = [
                ToolCall(
                    id=c["id"],
                    name=c["function"]["name"],
                    arguments=json.loads(c["function"].get("arguments") or "{}"),
                )
                for c in msg.get("tool_calls") or []
            ]
            usage = body.get("usage") or {}
            return ChatResponse(
                content=msg.get("content") or "",
                tool_calls=calls,
                model=body.get("model", self.model),
                usage=Usage(
                    prompt_tokens=usage.get("prompt_tokens", 0),
                    completion_tokens=usage.get("completion_tokens", 0),
                ),
                latency_ms=latency_ms,
            )
        except (KeyError, IndexError, TypeError, ValueError) as e:
            raise LlmError(f"unparsable provider response: {e!r}") from e


def _message(m) -> dict:
    d: dict = {"role": m.role, "content": m.content}
    if m.name:
        d["name"] = m.name
    if m.tool_call_id:
        d["tool_call_id"] = m.tool_call_id
    if m.tool_calls:
        d["tool_calls"] = [
            {
                "id": c.id,
                "type": "function",
                "function": {"name": c.name, "arguments": json.dumps(c.arguments, ensure_ascii=False)},
            }
            for c in m.tool_calls
        ]
    return d


def _backoff(attempt: int, retry_after: str | None) -> float:
    """Honour Retry-After (seconds or HTTP date); else exponential 1 s, 2 s, 4 s … capped."""
    if retry_after:
        try:
            return min(float(retry_after), MAX_BACKOFF_S)
        except ValueError:
            try:
                delta = parsedate_to_datetime(retry_after).timestamp() - time.time()
                return min(max(delta, 0.0), MAX_BACKOFF_S)
            except (TypeError, ValueError):
                pass
    return min(2.0**attempt, MAX_BACKOFF_S)
