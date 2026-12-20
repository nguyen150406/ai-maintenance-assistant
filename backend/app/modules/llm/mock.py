"""Offline LLM for tests and `LLM_PROVIDER=mock` (module-interfaces.md §1.5)."""

from __future__ import annotations

from app.modules.llm.interface import ChatRequest, ChatResponse


class MockLlmClient:
    """Answers by `request.purpose`. Unknown purposes get a fixed placeholder, never an error,
    so the full stack runs without a key. Every request is recorded in `calls`."""

    def __init__(self, responses: dict[str, str | ChatResponse] | None = None):
        self.responses = responses or {}
        self.calls: list[ChatRequest] = []

    def chat(self, request: ChatRequest) -> ChatResponse:
        self.calls.append(request)
        answer = self.responses.get(request.purpose, f"[mock llm: {request.purpose}]")
        if isinstance(answer, ChatResponse):
            return answer
        return ChatResponse(content=answer, model="mock")
