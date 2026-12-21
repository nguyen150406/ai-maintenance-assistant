"""Adapter for the Anthropic Messages API (Claude), via the official `anthropic` SDK.

Retries (408/409/429/5xx, timeouts, connection errors) are done by the SDK itself
(`max_retries`, exponential backoff, `retry-after`); this class only maps the final error.
"""

from __future__ import annotations

import json
import time
from typing import Any, Literal

import anthropic

from app.modules.llm.interface import ChatRequest, ChatResponse, LlmError, LlmUnavailable, ToolCall, Usage

DEFAULT_MODEL = "claude-haiku-5-5"
Effort = Literal["low", "medium", "high"]

JSON_INSTRUCTION = "Respond with a single JSON object only: no prose, no Markdown code fences."


class AnthropicClient:
    def __init__(
        self,
        *,
        api_key: str,
        model: str = DEFAULT_MODEL,
        effort: Effort = "low",
        timeout_s: float = 20.0,
        max_retries: int = 2,
        thinking: bool = True,
        client: Any = None,
    ):
        if not api_key:
            raise LlmError("missing API key for the LLM provider (ANTHROPIC_API_KEY)")
        self.model = model or DEFAULT_MODEL
        self.effort = effort
        self.thinking = thinking
        self._client = client or anthropic.Anthropic(
            api_key=api_key, timeout=timeout_s, max_retries=max_retries
        )

    def chat(self, request: ChatRequest) -> ChatResponse:
        params = self._params(request)
        started = time.monotonic()
        response = self.create(params)
        return self._parse(response, request, int((time.monotonic() - started) * 1000))

    def create(self, params: dict) -> Any:
        """Raw Messages API call with errors mapped; also used by the OCR engine (image input)."""
        try:
            return self._client.messages.create(**params)
        except anthropic.APIStatusError as e:
            if e.status_code in (408, 409, 429) or e.status_code >= 500:
                raise LlmUnavailable(f"HTTP {e.status_code}") from e
            # Never include the API key; the message is the provider's error text.
            raise LlmError(f"HTTP {e.status_code}: {e.message[:300]}") from e
        except anthropic.APIConnectionError as e:  # includes APITimeoutError
            raise LlmUnavailable(type(e).__name__) from e
        except anthropic.APIError as e:  # e.g. APIResponseValidationError
            raise LlmError(f"unparsable provider response: {e!r}") from e

    def _params(self, req: ChatRequest) -> dict:
        system = [m.content for m in req.messages if m.role == "system"]
        if req.response_format == "json":
            system.append(JSON_INSTRUCTION)
        messages = _messages(req.messages)
        if not messages or messages[-1]["role"] != "user":
            raise LlmError(
                "the last message must be a user or tool message (Claude has no assistant prefill)"
            )
        # `req.temperature` is deliberately not sent: claude-haiku-5-5 answers HTTP 400 to any
        # non-default temperature/top_p/top_k. Thinking is adaptive by default; no budget_tokens.
        p: dict = {
            "model": self.model,
            "max_tokens": req.max_tokens,
            "messages": messages,
            "output_config": {"effort": self.effort},
        }
        if not self.thinking:  # accepted by Haiku 5.5 at every effort this app offers (low, medium, high)
            p["thinking"] = {"type": "disabled"}
        if system:
            p["system"] = "\n\n".join(system)
        if req.tools:
            p["tools"] = [
                {"name": t.name, "description": t.description, "input_schema": t.parameters}
                for t in req.tools
            ]
            p["tool_choice"] = {"type": "auto"}
        return p

    def _parse(self, response: Any, req: ChatRequest, latency_ms: int) -> ChatResponse:
        if response.stop_reason == "refusal":
            category = getattr(getattr(response, "stop_details", None), "category", None)
            raise LlmError(f"model refused the request (category: {category or 'unknown'})")
        try:
            texts, calls = [], []
            for block in response.content:
                if block.type == "text":
                    texts.append(block.text)
                elif block.type == "tool_use":
                    calls.append(ToolCall(id=block.id, name=block.name, arguments=dict(block.input)))
                # "thinking" / "redacted_thinking" blocks are skipped.
            content = "".join(texts)
            if req.response_format == "json" and not calls:
                content = _json_only(content)
            return ChatResponse(
                content=content,
                tool_calls=calls,
                model=response.model or self.model,
                usage=Usage(
                    prompt_tokens=response.usage.input_tokens,
                    completion_tokens=response.usage.output_tokens,
                ),
                latency_ms=latency_ms,
            )
        except (AttributeError, TypeError, ValueError) as e:
            raise LlmError(f"unparsable provider response: {e!r}") from e


def _messages(messages) -> list[dict]:
    """Interface messages -> Anthropic turns. System messages go to the top-level `system`;
    consecutive tool results become one user message of `tool_result` blocks."""
    out: list[dict] = []
    for m in messages:
        if m.role == "system":
            continue
        if m.role == "tool":
            block = {"type": "tool_result", "tool_use_id": m.tool_call_id, "content": m.content}
            # User text is always a str here, so a list-content user turn holds only tool results.
            if out and out[-1]["role"] == "user" and isinstance(out[-1]["content"], list):
                out[-1]["content"].append(block)
            else:
                out.append({"role": "user", "content": [block]})
        elif m.role == "assistant" and m.tool_calls:
            blocks: list[dict] = [{"type": "text", "text": m.content}] if m.content else []
            blocks += [
                {"type": "tool_use", "id": c.id, "name": c.name, "input": c.arguments} for c in m.tool_calls
            ]
            out.append({"role": "assistant", "content": blocks})
        else:
            out.append({"role": m.role, "content": m.content})
    return out


def _json_only(text: str) -> str:
    """Strip Markdown code fences and check the result is JSON (no prefill to force it)."""
    s = text.strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[1] if "\n" in s else ""
        s = s.rsplit("```", 1)[0].strip()
    try:
        json.loads(s)
    except ValueError as e:
        raise LlmError(f"provider returned invalid JSON: {e}") from e
    return s
