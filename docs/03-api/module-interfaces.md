# Module Interfaces

- **Jira:** AMA-17 (M06.2) · **Owner:** Member 3 · **Reviewers:** Member 1, Member 2 (all three must approve) · **Status:** Draft for review
- **Depends on:** [system-design.md](../02-architecture/system-design.md) (AMA-16), data schema (AMA-11), FSM (AMA-14), safety policy (AMA-15)
- **Consolidates:** OCR contract (AMA-12), retrieval contract (AMA-13), agent tool contracts (AMA-27)
- **External API:** [openapi.yaml](openapi.yaml)

This document fixes the **in-process** interfaces between backend modules, so each owner can build and test against mocks. Each module exposes them in `backend/app/modules/<name>/interface.py` (system-design.md §2.1). Nothing else of a module is importable by another module.

Interfaces marked **proposed** are a starting point written by M3 so that the API and mocks can exist now. The owning document (in brackets) wins: when it is merged, its owner updates the section here in the same PR.

| Module | Interface | Called by | Owner | Status |
|---|---|---|---|---|
| `agent` | `Agent.handle_turn` | `sessions` | M2 | proposed (AMA-27) |
| `safety` | `SafetyGate.check_input`, `check_step` | `agent` | M2 | proposed (AMA-15) |
| `retrieval` | `Retriever.understand`, `search`, `rewrite` | `agent`, eval harness | M1 (+M2, M3) | proposed (AMA-13) |
| `rag` | `Generator.assess_evidence`, `generate_steps`, `abstain` | `agent`, eval harness | M3 | proposed (AMA-13) |
| `ocr` | `OcrEngine.extract` | `sessions` | M2 | proposed (AMA-12) |
| `llm` | `LlmClient.chat` | `rag`, `agent`, `retrieval` | M3 | **fixed here** (AMA-29 implements) |
| `kb` | read API | `retrieval`, `devices`, `safety` | M1 | in data-knowledge-base.md (AMA-24) |

## 1. Common rules

1. **DTOs are Pydantic v2 models** (`frozen=True`, `extra="forbid"`). Field names match the JSON fixtures in `contracts/fixtures/modules/` exactly, so a fixture loads with `Model.model_validate_json(...)`.
2. **Identifiers are natural keys** from `contracts/schemas/common.schema.json` (`section_id`, `model_id`, …) and are plain `str` in Python.
3. **Interfaces are synchronous.** FastAPI runs the turn in a worker thread. Async can be added later behind the same names if latency needs it.
4. **Errors.** A module raises only its own `<Module>Error` (subclass of `core.errors.ModuleError`) or `ModuleUnavailable`. The caller decides the degraded mode (system-design.md §7). No module returns `None` to mean "failed".
5. **Mocks.** Every interface has a `Mock<Name>` in `mock.py` that returns the fixtures below and needs no model, network or database. `MOCK_MODULES=ocr,agent` selects them (system-design.md §5).
6. **Determinism.** Given the same input, config, index version and LLM cache, every interface returns the same output (NFR-05).

## 2. Shared DTOs (`core/types.py`)

```python
FsmState = Literal["IDENTIFY", "SAFETY_CHECK", "RETRIEVE", "DIAGNOSE", "GUIDE",
                   "VERIFY", "RESOLVED", "ESCALATED", "BLOCKED"]
Decision = Literal["ALLOW", "ALLOW_WITH_WARNING", "BLOCK", "ESCALATE"]   # strictness order
Degraded = Literal["llm_unavailable", "dense_unavailable", "rerank_skipped", "ocr_unavailable"]

class Slots(BaseModel):            # same shape as openapi Slots
    category_id: str | None = None
    brand_id: str | None = None
    model_id: str | None = None
    error_code_id: str | None = None
    symptom_ids: list[str] = []
    confirmed: list[str] = []      # slot names the user confirmed explicitly

class HistoryItem(BaseModel):      # one earlier message, oldest first
    role: Literal["user", "assistant"]
    text: str
    kind: str | None = None        # AssistantReply.kind for assistant messages
    step_id: str | None = None

class LlmCallMeta(BaseModel):      # logged per turn; never the prompt or answer text
    model: str
    purpose: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int
    cache_hit: bool
```

`AssistantReply`, `OcrResult` and the other API shapes are generated from `openapi.yaml` into `core/api_models.py` (AMA-28), so modules and routers share one definition.

## 3. `agent` — called by `sessions` (proposed, AMA-27)

```python
class SessionState(BaseModel):
    session_id: str
    fsm_state: FsmState
    slots: Slots
    history: list[HistoryItem]          # previous turns: role, text, kind, step_id
    agent_memory: dict                  # opaque to sessions; persisted as JSONB and passed back
                                        # (hypotheses, questions_asked, causes_tried, corrective_rounds)

class TurnRequest(BaseModel):
    message: str | None
    choice_id: str | None
    confirmed_slots: dict | None        # openapi SlotsPatch
    ocr: OcrResult | None               # when the user confirms an upload

class TurnResult(BaseModel):
    reply: AssistantReply               # exactly the openapi AssistantReply
    new_state: FsmState
    slots: Slots
    agent_memory: dict
    retrieval_traces: list[RetrievalTrace]   # one per search round, persisted by sessions
    safety_decisions: list[SafetyDecision]   # every gate call, written to audit_log
    llm_calls: list[LlmCallMeta]             # model, tokens, latency, cache_hit (no text)

class Agent(Protocol):
    def handle_turn(self, state: SessionState, request: TurnRequest) -> TurnResult: ...
```

Rules:
- `sessions` never interprets `agent_memory`; it stores and returns it. The FSM fields that the ERD needs as columns (AMA-18) are `fsm_state` and `slots` only.
- `handle_turn` must not raise for a safety error: it fails closed and returns `ESCALATED` with `escalation.reason = safety_error`.
- Invalid transitions raise `AgentError("invalid_transition")`; `sessions` returns `500 internal_error` and keeps the old state.

Fixtures: `turn_result.question.json`, `turn_result.step.json`, `turn_result.blocked.json`.

## 4. `safety` — called by `agent` (proposed, AMA-15)

```python
class SafetyDecision(BaseModel):
    check: Literal["input", "step"]
    decision: Decision
    rule_ids: list[str]                 # e.g. ["SAF-ELEC-001"]; empty for ALLOW
    hazards: list[str]                  # common.schema.json#/$defs/hazard
    message_key: str | None             # template id in safety-policy.md §6
    input_hash: str                     # sha256 of the checked text; never the text itself
    rules_version: str                  # git hash of rules.yaml

class StepCandidate(BaseModel):
    step_id: str
    text: str
    safety_level: Literal["safe", "caution", "technician_only"]
    hazards: list[str]
    card_id: str | None
    requires_power_off: bool = False    # the generator says the device must be unplugged first

class SafetyGate(Protocol):
    def check_input(self, text: str, slots: Slots) -> SafetyDecision: ...
    def check_step(self, step: StepCandidate, slots: Slots) -> SafetyDecision: ...
```

Rules: no LLM, no network, no retrieval (NFR-01). `technician_only` → `ESCALATE` always. The agent keeps the strictest decision of the turn for `AssistantReply.safety`.

Fixtures: `safety_decision.allow.json`, `safety_decision.block.json`.

## 5. `retrieval` — called by `agent` and the eval harness (proposed, AMA-13)

```python
class Understanding(BaseModel):
    slots: Slots                        # extracted; never marks anything as confirmed
    language: Literal["vi", "en"]
    normalized_query: str
    missing_slots: list[str]            # slots that would narrow retrieval

class Filters(BaseModel):
    category_id: str | None = None
    brand_id: str | None = None
    model_id: str | None = None         # matches compatible models (data-knowledge-base.md)
    error_code_id: str | None = None
    source_types: list[str] | None = None

class RetrievedSection(BaseModel):
    section_id: str
    document_id: str
    rank: int                           # 1-based, final order
    score: float                        # final-stage score
    stage_scores: dict[str, float]      # {"lexical": .., "dense": .., "rrf": .., "rerank": ..}
    title: str
    heading_path: list[str]
    page: int | None
    url: str | None
    source_type: str
    trust_level: str
    text: str                           # section text, used by rag; never sent to the frontend whole
    brand_ids: list[str] = []           # empty = written for every brand
    publisher: str | None = None

class RetrievalTrace(BaseModel):
    round: int                          # 0 = first search, 1..2 = corrective rounds
    query: str
    rewritten_query: str | None
    filters: Filters
    index_version: str
    config_hash: str
    top: list[tuple[str, float]]        # (section_id, score) of the final top-k
    latency_ms: dict[str, int]          # per stage
    degraded: list[Degraded]

class SearchResult(BaseModel):
    sections: list[RetrievedSection]
    trace: RetrievalTrace

class Retriever(Protocol):
    def understand(self, text: str, slots: Slots) -> Understanding: ...
    def search(self, query: str, filters: Filters, k: int = 10, round: int = 0) -> SearchResult: ...
    def rewrite(self, query: str, history: list[HistoryItem], slots: Slots, use_llm: bool) -> str: ...
```

Rules: the dense or rerank stage failing is not an exception; it is reported in `trace.degraded` (system-design.md §7). `trace.top` is enough to write a TREC run line, so the eval harness and the API log the same thing.

Fixtures: `search_result.washer_no_spin.json`.

## 6. `rag` — called by `agent` and the eval harness (proposed, AMA-13)

```python
class EvidenceAssessment(BaseModel):
    verdict: Literal["SUFFICIENT", "INSUFFICIENT", "CONFLICTING"]
    reason: str
    supporting_section_ids: list[str]

class GeneratedStep(BaseModel):
    step_id: str
    text: str
    citation_section_ids: list[str]     # ≥ 1; each must be in the evidence passed in
    safety_level: Literal["safe", "caution", "technician_only"]
    hazards: list[str]
    card_id: str | None
    requires_power_off: bool = False    # the generator says the device must be unplugged first

class GenerationResult(BaseModel):
    steps: list[GeneratedStep]          # uncited or invalid steps already dropped
    dropped: int                        # steps removed by the citation validator
    llm_used: bool                      # False in evidence-only mode
    degraded: list[Degraded]
    answer: str = ""                    # direct answer, shown above the first step
    answer_section_ids: list[str] = []
    missing_slot: str | None = None     # the one thing the right answer still depends on
    llm_calls: list[LlmCallMeta] = []

class Generator(Protocol):
    def assess_evidence(self, query: str, sections: list[RetrievedSection]) -> EvidenceAssessment: ...
    def generate_steps(self, cause: str, sections: list[RetrievedSection],
                       slots: Slots, done_step_ids: list[str]) -> GenerationResult: ...
    def abstain(self, reason: str, slots: Slots) -> str: ...
```

Rules: `generate_steps` never returns a step whose citations are not in `sections` (NFR-02). When the LLM is unavailable it returns the matching repair-card steps verbatim with `llm_used=False` and `degraded=["llm_unavailable"]`. Converting `citation_section_ids` into the API `citations[]` (`c1`, `c2`, …) is done by the agent.

Fixtures: `generation_result.washer_no_spin.json`.

## 7. `ocr` — called by `sessions` (proposed, AMA-12)

```python
class OcrCandidate(BaseModel):
    value: str            # normalised KB id: brand_id, model_id or error_code_id
    display: str          # as shown to the user, e.g. "5C"
    confidence: float | None = None    # 0..1; None when the engine gives no meaningful score

OcrField = Literal["brand_id", "model_id", "error_code_id"]

class OcrIssue(BaseModel):
    code: Literal["UNREADABLE_IMAGE", "UNSUPPORTED_DEVICE", "MULTIPLE_CODES",
                  "AMBIGUOUS_CHARACTERS", "UNKNOWN_CODE", "ENGINE_ERROR"]
    field: OcrField | None = None
    message: str                       # for developers, never shown to users

class OcrResult(BaseModel):            # exactly the openapi OcrResult; schema: contracts/schemas/ocr-result.schema.json (AMA-12)
    status: Literal["ok", "uncertain", "failed"]
    needs_user_confirmation: bool
    candidates: dict[OcrField, list[OcrCandidate]]
    raw_text: str | None
    uncertain_fields: list[OcrField]
    missing_fields: list[OcrField]
    issues: list[OcrIssue]

class OcrEngine(Protocol):
    def extract(self, image: bytes, hint: Slots) -> OcrResult: ...
```

Rules: `extract` gets bytes already checked by `sessions` (type, size, EXIF stripped). Candidates that do not map to a KB id are left out of `candidates` but kept in `raw_text`. An engine crash returns `status="failed"` with an `ENGINE_ERROR` issue; `sessions` adds `ocr_unavailable` only when the engine is not loaded. Consumers decide on `status` and the field lists, never on `confidence` (ocr-design.md §2).

Fixtures: `ocr_result.{ok,uncertain,failed,unsupported_device,multiple_codes}.json` (AMA-12).

## 8. `llm` — fixed here, implemented in AMA-29

```python
class Message(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: str
    name: str | None = None
    tool_call_id: str | None = None     # role "tool": which call this answers
    tool_calls: list[ToolCall] = []     # role "assistant": calls it made earlier in the loop

class ToolSpec(BaseModel):
    name: str
    description: str
    parameters: dict                    # JSON Schema

class ChatRequest(BaseModel):
    messages: list[Message]
    tools: list[ToolSpec] = []
    response_format: Literal["text", "json"] = "text"
    temperature: float = 0.0
    max_tokens: int = 1024
    purpose: str                        # "rag.generate", "agent.question", "retrieval.rewrite", ...

class ChatResponse(BaseModel):
    content: str
    tool_calls: list[ToolCall]          # ToolCall(id, name, arguments: dict)
    model: str                          # pinned id actually used
    usage: Usage                        # Usage(prompt_tokens, completion_tokens)
    latency_ms: int
    cache_hit: bool

class LlmClient(Protocol):
    def chat(self, request: ChatRequest) -> ChatResponse: ...
```

Rules (ADR-0005):
- Provider-specific code only in `llm/providers/<name>.py`. Selection by `LLM_PROVIDER`; model by `LLM_MODEL`.
- Cache key = sha256 of `(provider, model, messages, tools, response_format, temperature, max_tokens)`. `LLM_CACHE=read_only` raises `LlmCacheMiss` on a miss, so CI and reported experiments never call the network.
- Timeouts, retries with backoff and 429 handling are inside the adapter. After the last retry it raises `ModuleUnavailable("llm")`; callers switch to evidence-only mode.
- `MockLlmClient` answers from a dict keyed by `purpose`, so tests need no cache files.
- `LLM_PROVIDER=openai_compat` + `LLM_BASE_URL` serves any OpenAI-compatible endpoint (e.g. a local llama-server) without a new class.

## 9. Fixtures

`contracts/fixtures/modules/` holds one JSON file per example above. They use the same IDs as the AMA-11 fixtures (`card:washer:no-spin`, `src:samsung-vn-laundry-support#s0002`, …), so a mock turn, a mock search and a mock card tell the same story. The API mock server returns the examples embedded in `openapi.yaml`, which are built from the same files.

Until the backend exists (AMA-28), the fixtures are plain JSON. AMA-28 adds a test that loads every fixture into its Pydantic DTO, so a field rename breaks CI.

## 10. Open points for reviewers

1. **M2:** are `agent_memory` (opaque JSONB) and the `SessionState` fields enough for the FSM persistence table in agent-design.md A5? If AMA-14 needs more columns (for example `questions_asked` for analytics), list them and AMA-18 adds them.
2. **M2:** safety `message_key` templates (safety-policy.md §6) — the agent renders them; confirm that the gate does not return free text.
3. **M1:** does `search` take `k` per stage (lexical/dense depth, rerank depth) or only the final `k`, with the depths in config? This draft assumes config.
4. **M1/M3:** the split of `retrieval.understand` (QU, M3) and `search` (facade, M1) inside one module, as listed in system-design.md §9.1.
