"""DTOs shared by several modules (module-interfaces.md §2)."""

from __future__ import annotations

from typing import Literal, TypeVar

from pydantic import BaseModel, ConfigDict

FsmState = Literal[
    "IDENTIFY", "SAFETY_CHECK", "RETRIEVE", "DIAGNOSE", "GUIDE", "VERIFY", "RESOLVED", "ESCALATED", "BLOCKED"
]
TERMINAL_STATES = frozenset({"RESOLVED", "ESCALATED", "BLOCKED"})
# A message reopens the first two (agent-design.md rows 23-24), never a safety stop.
CLOSED_STATES = frozenset({"BLOCKED"})
Decision = Literal["ALLOW", "ALLOW_WITH_WARNING", "BLOCK", "ESCALATE"]  # strictness order
Degraded = Literal["llm_unavailable", "dense_unavailable", "rerank_skipped", "ocr_unavailable"]
SlotName = Literal["category_id", "brand_id", "model_id", "error_code_id", "symptom_ids"]
M = TypeVar("M", bound=BaseModel)


class Dto(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Slots(Dto):  # same shape as openapi Slots
    category_id: str | None = None
    brand_id: str | None = None
    model_id: str | None = None
    error_code_id: str | None = None
    symptom_ids: list[str] = []
    confirmed: list[SlotName] = []  # slot names the user confirmed explicitly


class HistoryItem(Dto):  # one earlier message, oldest first
    role: Literal["user", "assistant"]
    text: str
    kind: str | None = None  # AssistantReply.kind for assistant messages
    step_id: str | None = None


class LlmCallMeta(Dto):  # logged per turn; never the prompt or answer text
    model: str
    purpose: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int
    cache_hit: bool


def load_fixture(model: type[M], name: str) -> M:
    """Load contracts/fixtures/modules/<name>.json into a DTO (used by every mock.py)."""
    from app.core.settings import FIXTURES_DIR

    return model.model_validate_json((FIXTURES_DIR / "modules" / f"{name}.json").read_text(encoding="utf-8"))
