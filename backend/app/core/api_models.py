"""Pydantic models of the HTTP API, written from docs/03-api/openapi.yaml (the contract wins).

Routers return these with `response_model_exclude_none=True`, so optional fields are omitted
rather than sent as null. app/tests/contract.py validates every tested response against the
openapi schema, so a drift between this file and the contract fails CI.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.core.types import Decision, Degraded, FsmState, Slots

CategoryId = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]*$")]
BrandId = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]*$")]
ModelId = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]*:[a-z0-9][a-z0-9-]*$")]
SymptomId = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$")]
ErrorCodeId = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]*:[a-z][a-z0-9_]*:[A-Z0-9-]+$")]
EscalationReason = Literal[
    "causes_exhausted",
    "escalate_if_matched",
    "technician_only_step",
    "insufficient_evidence",
    "turn_limit",
    "safety_block",
    "safety_error",
]
WorkOrderStatus = Literal["OPEN", "IN_PROGRESS", "DONE", "CANCELLED"]


class Api(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Page(Api):
    page: int
    page_size: int
    total: int


# ---------- auth
class Credentials(Api):
    email: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, to_lower=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
        ),
    ]
    password: str = Field(min_length=8, max_length=128)


class User(Api):
    user_id: UUID
    email: str
    created_at: datetime


# ---------- catalog (vocabulary files carry more fields than the UI needs: ignore them)
class LocalizedText(Api):
    vi: str
    en: str | None = None


class CatalogItem(BaseModel):
    model_config = ConfigDict(extra="ignore")


class Category(CatalogItem):
    category_id: str
    name: LocalizedText
    tier: int
    user_scope: LocalizedText | None = None
    technician_boundary: LocalizedText | None = None


class BrandSupport(Api):
    url: str | None = None
    hotline: str | None = None


class Brand(CatalogItem):
    brand_id: str
    name: str
    category_ids: list[str]
    support: BrandSupport | None = None


class DeviceModel(CatalogItem):
    model_id: str
    brand_id: str
    category_id: str
    model_code: str
    variants: list[str] = []


class Symptom(CatalogItem):
    symptom_id: str
    category_id: str
    label: LocalizedText


class ErrorCode(CatalogItem):
    error_code_id: str
    brand_id: str
    category_id: str
    code: str
    aliases: list[str] = []
    meaning: LocalizedText


# ---------- sessions and turns
class SlotsPatch(Api):
    category_id: CategoryId | None = None
    brand_id: BrandId | None = None
    model_id: ModelId | None = None
    error_code_id: ErrorCodeId | None = None
    symptom_ids: list[SymptomId] | None = Field(default=None, max_length=5)

    @model_validator(mode="after")
    def _not_empty(self):
        if not self.model_fields_set:
            raise ValueError("at least one slot is required")
        return self


class SessionCreate(Api):
    message: str | None = Field(default=None, min_length=1, max_length=2000)
    slots: SlotsPatch | None = None


class TurnInput(Api):
    message: str | None = Field(default=None, min_length=1, max_length=2000)
    choice_id: str | None = None
    confirmed_slots: SlotsPatch | None = None
    upload_id: UUID | None = None

    @model_validator(mode="after")
    def _one_input(self):
        if self.message is None and self.choice_id is None and self.confirmed_slots is None:
            raise ValueError("one of message, choice_id, confirmed_slots is required")
        return self


class Choice(Api):
    id: str
    label: str


class Step(Api):
    step_id: str
    index: int
    total: int | None = None
    text: str
    safety_level: Literal["safe", "caution"]
    precautions: list[str] | None = None
    citation_ids: list[str]


class Citation(Api):
    citation_id: str
    section_id: str
    document_id: str
    title: str
    heading_path: list[str] | None = None
    page: int | None = None
    url: str | None = None
    source_type: Literal["manual", "official_support_article", "ifixit_guide", "web_article"]
    trust_level: Literal["high", "medium", "low"]
    excerpt: str | None = Field(default=None, max_length=300)
    attribution: str | None = None


class SafetyWarning(Api):
    rule_id: str
    hazard: str
    message: str


class SafetyOutcome(Api):
    decision: Decision
    rule_ids: list[str]


class EscalationInfo(Api):
    reason: EscalationReason
    support: BrandSupport | None = None


class AssistantReply(Api):
    kind: Literal["question", "step", "info", "abstain", "resolved", "escalated", "blocked"]
    state: FsmState
    message: str
    choices: list[Choice] | None = None
    step: Step | None = None
    citations: list[Citation]
    warnings: list[SafetyWarning]
    safety: SafetyOutcome
    slots: Slots
    escalation: EscalationInfo | None = None
    degraded: list[Degraded]


class Turn(Api):
    turn_id: UUID
    seq: int
    created_at: datetime
    input: TurnInput
    reply: AssistantReply


class SessionSummary(Api):
    session_id: UUID
    title: str
    state: FsmState
    slots: Slots
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None = None


class SessionDetail(SessionSummary):
    turns: list[Turn]


class SessionCreated(Api):
    session: SessionSummary
    turn: Turn | None


class SessionPage(Page):
    items: list[SessionSummary]


# ---------- uploads / OCR
class OcrCandidate(Api):
    value: str
    display: str
    confidence: float = Field(ge=0, le=1)


OcrField = Literal["brand_id", "model_id", "error_code_id"]


class OcrIssue(Api):  # why a result is not `ok` (contracts/schemas/ocr-result.schema.json, AMA-12)
    code: Literal[
        "UNREADABLE_IMAGE",
        "UNSUPPORTED_DEVICE",
        "MULTIPLE_CODES",
        "AMBIGUOUS_CHARACTERS",
        "UNKNOWN_CODE",
        "ENGINE_ERROR",
    ]
    field: OcrField | None = None
    message: str  # for developers, never shown to users


class OcrResult(Api):
    status: Literal["ok", "uncertain", "failed"]
    needs_user_confirmation: bool
    candidates: dict[OcrField, list[OcrCandidate]]
    raw_text: str | None = None
    uncertain_fields: list[OcrField] = []
    missing_fields: list[OcrField] = []
    issues: list[OcrIssue] = []


class Upload(Api):
    upload_id: UUID
    created_at: datetime
    expires_at: datetime
    ocr: OcrResult


# ---------- escalation and work orders
class DeviceInfo(Api):
    category: str | None = None
    brand: str | None = None
    model_code: str | None = None


class StepTried(Api):
    text: str
    outcome: Literal["resolved", "not_resolved", "skipped", "unknown"]


class EscalationSummary(Api):
    session_id: UUID
    state: Literal["ESCALATED", "BLOCKED"]
    reason: EscalationReason
    device: DeviceInfo
    symptoms: list[str]
    error_codes: list[str]
    steps_tried: list[StepTried]
    support: BrandSupport | None = None
    generated_at: datetime
    text: str


class WorkOrderCreate(Api):
    session_id: UUID
    note: str | None = Field(default=None, max_length=1000)


class WorkOrderUpdate(Api):
    status: WorkOrderStatus | None = None
    note: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def _not_empty(self):
        if not self.model_fields_set:
            raise ValueError("status or note is required")
        return self


class WorkOrder(Api):
    work_order_id: UUID
    session_id: UUID
    status: WorkOrderStatus
    note: str | None = None
    summary: EscalationSummary
    created_at: datetime
    updated_at: datetime


class WorkOrderPage(Page):
    items: list[WorkOrder]
