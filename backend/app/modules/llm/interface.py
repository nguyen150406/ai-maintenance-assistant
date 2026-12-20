"""Public surface of the llm module (module-interfaces.md §8, ADR-0005).

Other modules import only from here. Provider-specific code lives in `providers/`.
"""

from __future__ import annotations

from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field

from app.core.errors import ModuleError, ModuleUnavailable


class _Dto(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class ToolCall(_Dto):
    id: str
    name: str
    arguments: dict[str, Any]


class Message(_Dto):
    role: Literal["system", "user", "assistant", "tool"]
    content: str
    name: str | None = None
    tool_call_id: str | None = None  # role "tool": which call this answers
    tool_calls: list[ToolCall] = []  # role "assistant": calls it made earlier


class ToolSpec(_Dto):
    name: str
    description: str
    parameters: dict[str, Any]  # JSON Schema


class ChatRequest(_Dto):
    messages: list[Message] = Field(min_length=1)
    tools: list[ToolSpec] = []
    response_format: Literal["text", "json"] = "text"
    temperature: float = Field(0.0, ge=0, le=2)
    max_tokens: int = Field(1024, ge=1)
    purpose: str  # "rag.generate", "agent.question", ... (logging and mocks; not part of the cache key)


class Usage(_Dto):
    prompt_tokens: int = 0
    completion_tokens: int = 0


class ChatResponse(_Dto):
    content: str
    tool_calls: list[ToolCall] = []
    model: str
    usage: Usage = Usage()
    latency_ms: int = 0
    cache_hit: bool = False


class LlmClient(Protocol):
    def chat(self, request: ChatRequest) -> ChatResponse: ...


class LlmError(ModuleError):
    """Non-retriable failure: bad request, auth error, unparsable provider response."""


class LlmCacheMiss(LlmError):
    """LLM_CACHE=read_only and the request is not cached. CI and reported experiments fail loudly."""


class LlmUnavailable(ModuleUnavailable):
    """Timeouts, 5xx or rate limits after the last retry. Callers switch to evidence-only mode."""

    def __init__(self, reason: str = ""):
        super().__init__("llm", reason)
