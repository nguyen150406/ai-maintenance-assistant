"""The diagnostic agent: the FSM of docs/04-ai/agent-design.md over retrieval, generation and the Safety Gate.

The LLM only proposes text and one thing to ask for; this file decides what happens. Every turn starts with
`check_input`; a BLOCK or ESCALATE ends the session before any retrieval or LLM call. Every step passes
`check_step` before it is shown. Row numbers in comments are those of the design's transition table (A3).

ponytail: the hypothesis is always the retrieved evidence. The repair cards are searched like any other
section, but their cause questions (rows 6, 10-12) wait until a member approves the cards (all are `draft`).
"""

from __future__ import annotations

import logging
import re

from app.core.api_models import (
    AssistantReply,
    Choice,
    Citation,
    EscalationInfo,
    SafetyOutcome,
    SafetyWarning,
    Step,
)
from app.core.pipeline import analyze, context, detect, safety
from app.core.types import CLOSED_STATES, TERMINAL_STATES, Slots
from app.modules.agent.interface import AgentError, SessionState, TurnRequest, TurnResult
from app.modules.agent.messages import FILLER, FIXED, NOT_FIXED, STILL_BROKEN, TEXT, THANKS
from app.modules.agent.mock import apply_confirmed
from app.modules.devices.interface import Catalog
from app.modules.rag.interface import GenerationResult, Generator
from app.modules.retrieval.interface import Filters, RetrievedSection, Retriever
from app.modules.safety.interface import SafetyDecision, SafetyGate, StepCandidate
from app.modules.safety.service import message as safety_message

log = logging.getLogger(__name__)
MAX_QUESTIONS, MAX_TURNS = 3, 12  # A4.2
FOLLOW_UP_K, LEFT_K = 5, 10  # sections for a question about a step, and for what is left to try (A4)
MIN_SECTIONS = 3  # fewer hits than this: search again without the model and the code (row 5)
MAIN_CATEGORIES = (
    "washer",
    "air_conditioner",
    "refrigerator",
    "television",
    "water_heater",
    "ro_purifier",
    "cooktop",
    "fan",
)  # offered as buttons; the KB covers more, and the question says that any other can be typed
MAX_BRANDS = 8  # buttons of the brand question, in the order of vocab/brands.jsonl; others can be typed
DEVICE = ("category_id", "brand_id", "model_id", "error_code_id")
TECHNICIAN = "technician_only_step"
SLOT_PREFIX = "slot:"  # choice ids of a slot question: "slot:brand_id:lg", "slot:brand_id:" = I don't know


class _Turn:
    """What one turn collects for the TurnResult."""

    def __init__(self, slots: Slots, memory: dict):
        self.slots, self.memory = slots, memory
        self.traces, self.decisions, self.calls = [], [], []
        self.warnings: dict[str, SafetyWarning] = {}
        self.degraded: list[str] = []

    @property
    def t(self) -> dict[str, str]:
        return TEXT[self.memory["language"]]


def filters_of(slots: Slots) -> dict:
    return {n: v for n in DEVICE if (v := getattr(slots, n))}


def _blank(slots: Slots) -> Slots:
    """The same record without what is known: what a message says by itself."""
    known = {"category_id": None, "brand_id": None, "model_id": None, "error_code_id": None}
    return slots.model_copy(update=known | {"symptom_ids": [], "confirmed": []})


class RagAgent:
    def __init__(self, retriever: Retriever, generator: Generator, gate: SafetyGate, catalog: Catalog):
        self.retriever, self.generator, self.gate, self.catalog = retriever, generator, gate, catalog
        self._symptom_labels = {s.symptom_id: s.label.vi for s in catalog.symptoms(None)}
        self._brands = {
            w for b in catalog.brands(None) for w in analyze.WORD.findall(analyze.fold(b.name.lower()))
        }

    def _said(self, text: str, slots: Slots) -> Slots:
        """What a message says by itself, read by someone who knows the session: with a known air conditioner,
        "quạt không quay" is about its fan, and "E4" is the code of that machine."""
        return self.retriever.understand(text, _blank(slots), known=slots).slots

    # ------------------------------------------------------------------ one turn
    def handle_turn(self, state: SessionState, request: TurnRequest) -> TurnResult:
        if state.fsm_state in CLOSED_STATES:
            raise AgentError("invalid_transition")
        text = (request.message or "").strip()
        memory = {"language": "vi", "problem": [], "asked": [], "plan": [], "shown": 0, "tried": []}
        memory |= {"answer": ""} | state.agent_memory
        polite = False
        if state.fsm_state in TERMINAL_STATES:
            reopened = self._reopen(state, memory, text, request)
            polite, state = reopened is None, reopened or state
        turn = _Turn(apply_confirmed(state.slots, request), memory)
        if text and not memory["problem"]:  # the first message sets the language of the whole session
            memory["language"] = self.retriever.understand(text, turn.slots).language

        # G1-G3: before any retrieval or LLM call. A symptom picked from the list counts like a typed one.
        picked = [s for s in turn.slots.symptom_ids if s not in state.slots.symptom_ids]
        checked = ". ".join([text, *(self._symptom_labels.get(s, "") for s in picked)]).strip(". ")
        try:
            decision = self.gate.check_input(checked, turn.slots)
        except Exception:  # noqa: BLE001  fail closed (G3)
            log.exception("safety gate failed")
            return self._safety_error(turn)
        turn.decisions.append(decision)
        if decision.decision == "BLOCK":
            return self._end(turn, "blocked", "BLOCKED", "safety_block", self._say(turn, decision))
        if decision.decision == "ESCALATE":
            return self._end(
                turn, "escalated", "ESCALATED", "technician_only_step", self._say(turn, decision)
            )
        self._warn(turn, decision)
        if polite:  # "cảm ơn nhé" after "fixed" is no new problem
            return self._end(turn, "resolved", "RESOLVED", None, turn.t["bye"])

        result = self._next(state, request, text, turn)
        users = sum(h.role == "user" for h in state.history) + 1 - memory.get("before", 0)
        if users >= MAX_TURNS and result.new_state not in TERMINAL_STATES:  # G4
            return self._end(turn, "escalated", "ESCALATED", "turn_limit", turn.t["turn_limit"])
        return result

    def _reopen(
        self, state: SessionState, memory: dict, text: str, request: TurnRequest
    ) -> SessionState | None:
        """Rows 23-24. The machine stays known; questions and turns count anew. The problem stays too, unless
        the message after "fixed" describes another one: "nhưng tủ lạnh của tôi là LG" adds a fact to the old
        problem. None: the user only says thanks."""
        rest = THANKS.sub(" ", text.lower())
        said = self._said(rest, state.slots)
        told = [n for n in ("category_id", "brand_id", "model_id") if getattr(said, n)]
        fact = any(getattr(said, n) != getattr(state.slots, n) for n in told) or bool(request.confirmed_slots)
        new = bool(said.symptom_ids or said.error_code_id) or self._described(rest)
        fixed = state.fsm_state == "RESOLVED"
        if fixed and not fact and not new and rest != text.lower():
            return None
        before = sum(h.role == "user" for h in state.history)
        memory |= {"plan": [], "shown": 0, "asked": [], "before": before}
        slots = state.slots
        if fixed and not STILL_BROKEN.search(rest) and (new or not fact):
            memory |= {"problem": [], "tried": []}
            slots = slots.model_copy(update={"error_code_id": None, "symptom_ids": []})
        return state.model_copy(update={"fsm_state": "IDENTIFY", "slots": slots})

    def _next(self, state: SessionState, request: TurnRequest, text: str, turn: _Turn) -> TurnResult:
        choice = request.choice_id or ""
        if choice == "resolved":  # row 17
            return self._end(turn, "resolved", "RESOLVED", None, turn.t["bye"])
        if choice == "not_resolved":  # rows 18-19
            if not turn.memory["plan"] and self._may_ask(turn, "problem"):
                return self._ask(
                    turn, "problem", "IDENTIFY"
                )  # row 25: an answer did not help, no step was tried
            self._mark_tried(turn)
            return self._guide(turn)
        if choice.startswith(SLOT_PREFIX):
            _, name, value = choice.split(":", 2)
            if value:
                turn.slots = turn.slots.model_copy(
                    update={name: value, "confirmed": [*turn.slots.confirmed, name]}
                )
        elif text and state.fsm_state == "VERIFY":
            low = analyze.normalize(text)
            changed = self.retriever.understand(text, turn.slots).slots != turn.slots
            short = len(analyze.WORD.findall(low)) <= 8
            if short and not changed and STILL_BROKEN.search(low):
                self._mark_tried(turn)
                return self._guide(turn)
            if short and not changed and FIXED.search(low) and not NOT_FIXED.search(low):
                return self._end(turn, "resolved", "RESOLVED", None, turn.t["bye"])
            if not changed and len(analyze.WORD.findall(low)) < 3:  # row 22
                return self._reply(
                    turn, "question", "VERIFY", turn.t["check_again"], choices=self._outcome(turn, "")
                )
        if text and turn.memory["problem"]:
            answers = self._answers_question(state, turn, text)
            if not answers and (notes := self._read(state, turn, text)):
                return self._follow(state, turn, text, notes)
        if text:
            self._remember(turn, text)
        return self._diagnose(turn)

    # ------------------------------------------------------------------ what a later message does (A4)
    def _answers_question(self, state: SessionState, turn: _Turn, text: str) -> bool:
        """ "là máy giặt ạ" after "which appliance?" needs no notes call: it is joined (measured: no gain)."""
        asked = turn.memory["asked"][-1] if turn.memory["asked"] and state.fsm_state != "VERIFY" else ""
        if asked not in DEVICE:
            return False
        said = self._said(text, turn.slots)
        return bool(getattr(said, asked)) and not said.symptom_ids and len(analyze.WORD.findall(text)) <= 6

    def _case(self, state: SessionState, turn: _Turn, text: str) -> context.Case:
        memory, label = turn.memory, self.catalog.describe(turn.slots)
        asked = state.fsm_state != "VERIFY" and memory["asked"]
        step = (
            memory["plan"][memory["shown"] - 1]["text"] if 0 < memory["shown"] <= len(memory["plan"]) else ""
        )
        return context.Case(
            problem=" ".join(memory["problem"]),
            machine=" ".join(n for n in (self._category(turn), label.brand, label.model_code) if n),
            code=" ".join(label.error_codes),
            answer=turn.t[f"ask_{asked[-1]}"] if asked else memory["answer"],
            step="" if asked else step,
            done=memory["tried"],
            message=text,
        )

    def _read(self, state: SessionState, turn: _Turn, text: str) -> dict | None:
        case = self._case(state, turn, text)
        said = " ".join(
            [
                *(h.text for h in state.history if h.role == "user"),
                case.problem,
                case.machine,
                case.code,
                text,
            ]
        )
        notes, calls = self.generator.read_message(case, said, self.retriever.vocab)
        turn.calls += calls
        return notes

    def _follow(self, state: SessionState, turn: _Turn, text: str, notes: dict) -> TurnResult:
        memory, kind = turn.memory, notes["kind"]
        if kind in ("new", "fact"):
            self._restate(turn, notes)
        elif state.fsm_state == "VERIFY" and kind == "question":
            return self._explain(state, turn, text, notes["question"])
        elif state.fsm_state == "VERIFY" and memory["shown"]:
            if kind == "later":  # the same step again
                memory["shown"] -= 1
                return self._guide(turn)
            self._mark_tried(turn)
            return (
                self._guide(turn)
                if memory["shown"] < len(memory["plan"])
                else self._what_is_left(state, turn)
            )
        return self._diagnose(turn)

    def _restate(self, turn: _Turn, notes: dict) -> None:
        """The problem as the notes state it. What the user says now wins over an earlier pick from a list."""
        memory, problem, slots = turn.memory, notes["problem"], turn.slots
        said = self._said(problem, slots)
        changed = [n for n in DEVICE if getattr(said, n) and getattr(said, n) != getattr(slots, n)]
        if notes["kind"] == "new":
            memory |= {"asked": [], "tried": []}
            other = "category_id" in changed
            slots = (
                _blank(slots)
                if other
                else slots.model_copy(update={"error_code_id": None, "symptom_ids": []})
            )
        elif changed:  # a code or model read with the wrong brand is read again
            slots = slots.model_copy(
                update={"error_code_id": None, "model_id": None if "brand_id" in changed else slots.model_id}
                | {"confirmed": [c for c in slots.confirmed if c not in changed]}
            )
        turn.slots = self.retriever.understand(problem, slots).slots
        memory["problem"] = [problem]

    def _explain(self, state: SessionState, turn: _Turn, text: str, question: str) -> TurnResult:
        """Answer a question about the last answer; the user stays at the step they are on."""
        said = filters_of(self._said(question, turn.slots))
        turn.slots = turn.slots.model_copy(  # "it is a Samsung, by the way. Where is the filter?"
            update={n: v for n, v in said.items() if not getattr(turn.slots, n)}
        )
        memory, case = turn.memory, self._case(state, turn, text)
        step = memory["plan"][memory["shown"] - 1] if 0 < memory["shown"] <= len(memory["plan"]) else None
        found = self.retriever.search(self._query(turn, question), Filters(**filters_of(turn.slots)), k=10)
        turn.traces.append(found.trace)
        turn.degraded += found.trace.degraded
        own = self.retriever.sections(step["citation_section_ids"]) if step else []
        sections = list({s.section_id: s for s in [*own, *found.sections]}.values())[:FOLLOW_UP_K]
        made = self.generator.follow_up(case, "question", sections, memory["language"], question)
        turn.calls += made.llm_calls
        turn.degraded += made.degraded
        if not made.llm_used or not made.answer:
            return self._reply(turn, "info", "VERIFY", turn.t["llm_down"], choices=self._outcome(turn, ""))
        try:  # it may describe work, so it passes the gate like a step
            decision = self.gate.check_step(
                StepCandidate(
                    step_id="answer", text=made.answer, safety_level="safe", hazards=[], card_id=None
                ),
                turn.slots,
            )
        except Exception:  # noqa: BLE001  fail closed (G3)
            log.exception("safety gate failed")
            return self._safety_error(turn)
        turn.decisions.append(decision)
        if decision.decision not in ("ALLOW", "ALLOW_WITH_WARNING"):
            return self._end(
                turn, "escalated", "ESCALATED", "technician_only_step", self._say(turn, decision)
            )
        self._warn(turn, decision)
        by_id = {s.section_id: self._citation(turn, s) for s in sections}
        sources = list({by_id[i].document_id: by_id[i] for i in made.answer_section_ids}.values())
        cited = [c.model_copy(update={"citation_id": f"c{n}"}) for n, c in enumerate(sources, 1)]
        marks = "".join(f"[{c.citation_id}]" for c in cited)
        total = sum(s["safety_level"] != "technician_only" for s in memory["plan"])
        return self._reply(
            turn,
            "info",
            "VERIFY",
            f"{made.answer} {marks}".strip(),
            citations=cited,
            choices=self._outcome(turn, "" if step else "info_", more=memory["shown"] < total),
        )

    def _what_is_left(self, state: SessionState, turn: _Turn) -> TurnResult:
        """Every step was done and the user asks for more: other causes from more sections, or row 19."""
        case = self._case(state, turn, "")
        found = self.retriever.search(
            self._query(turn, case.problem), Filters(**filters_of(turn.slots)), k=LEFT_K
        )
        turn.traces.append(found.trace)
        turn.degraded += found.trace.degraded
        made = self.generator.follow_up(case, "done", found.sections, turn.memory["language"], None)
        turn.calls += made.llm_calls
        turn.degraded += made.degraded
        if not made.steps:
            return self._end(turn, "escalated", "ESCALATED", "causes_exhausted", turn.t["exhausted"])
        return self._start_plan(turn, made, found.sections)

    @staticmethod
    def _mark_tried(turn: _Turn) -> None:
        memory = turn.memory
        if 0 < memory["shown"] <= len(memory["plan"]):
            memory["tried"] = [*memory["tried"], memory["plan"][memory["shown"] - 1]["text"]]

    def _remember(self, turn: _Turn, text: str) -> None:
        """Add the message to the problem. Another appliance than before starts a new problem (row 21)."""
        said = self._said(text, turn.slots)
        if turn.slots.category_id and said.category_id not in (None, turn.slots.category_id):
            turn.slots, turn.memory["problem"], turn.memory["asked"] = said, [], []
            turn.memory["tried"] = []
        else:
            turn.slots = self.retriever.understand(text, turn.slots).slots
        turn.memory["problem"] = [*turn.memory["problem"], text]

    # ------------------------------------------------------------------ IDENTIFY and RETRIEVE
    def _diagnose(self, turn: _Turn) -> TurnResult:
        slots, problem = turn.slots, " ".join(turn.memory["problem"])
        if not slots.category_id and self._may_ask(turn, "category_id"):  # row 1
            return self._ask(turn, "category_id", "IDENTIFY")
        if not (slots.symptom_ids or slots.error_code_id or self._described(problem)):
            if self._may_ask(turn, "problem"):
                return self._ask(turn, "problem", "IDENTIFY")
            return self._abstain(turn)  # row 3
        if slots.error_code_id is None and not slots.brand_id and self._shared_code(problem, slots):
            if self._may_ask(turn, "brand_id"):  # the same code means different things on two brands
                return self._ask(turn, "brand_id", "IDENTIFY")

        query = self._query(turn, problem)
        filters = Filters(**filters_of(slots))
        found = self.retriever.search(query, filters, k=10)
        turn.traces.append(found.trace)
        if len(found.sections) < MIN_SECTIONS and (filters.model_id or filters.error_code_id):  # row 5
            relaxed = filters.model_copy(update={"model_id": None, "error_code_id": None})
            found = self.retriever.search(query, relaxed, k=10, round=1)
            turn.traces.append(found.trace)
        turn.degraded += found.trace.degraded
        if self.generator.assess_evidence(query, found.sections).verdict == "INSUFFICIENT":
            return self._abstain(turn)

        tried = turn.memory["tried"]
        cause = query + (f"\n(Already tried, do not repeat: {' '.join(tried)})" if tried else "")
        made = self.generator.generate_steps(cause, found.sections, slots, [])
        turn.calls += made.llm_calls
        turn.degraded += made.degraded
        if not made.llm_used:  # evidence-only mode (A4.3): titles and links, never raw instructions
            return self._reply(
                turn,
                "info",
                "VERIFY",
                turn.t["llm_down"],
                citations=[self._citation(turn, s) for s in found.sections[:3]],
                choices=self._outcome(turn, "info_"),
            )
        known = made.missing_slot and getattr(slots, made.missing_slot)
        if not (made.steps or made.answer_section_ids):
            if made.missing_slot and not known and self._may_ask(turn, made.missing_slot):  # row 8
                return self._ask(turn, made.missing_slot, "DIAGNOSE")
            for name in ("brand_id", "error_code_id"):
                if not getattr(slots, name) and self._may_ask(turn, name):
                    return self._ask(turn, name, "DIAGNOSE")
            return self._abstain(turn, made.answer)  # row 9
        return self._start_plan(turn, made, found.sections)

    def _query(self, turn: _Turn, problem: str) -> str:
        """The problem in the user's words, plus what they picked instead of typing."""
        slots, vi = turn.slots, turn.memory["language"] == "vi"
        label = self.catalog.describe(slots)
        names = [
            self._category(turn),
            label.brand,
            label.model_code,
            *label.error_codes,
        ]
        if not problem:
            names += [
                s.label.vi if vi else s.label.en
                for s in self.catalog.symptoms(slots.category_id)
                if s.symptom_id in slots.symptom_ids
            ]
        said = analyze.fold(analyze.normalize(problem))
        extra = [n for n in names if n and analyze.fold(analyze.normalize(n)) not in said]
        return " ".join([*extra, problem]).strip()

    def _category(self, turn: _Turn) -> str | None:
        names = {c.category_id: c.name for c in self.catalog.categories()}
        name = names.get(turn.slots.category_id)
        return name and (name.vi if turn.memory["language"] == "vi" else name.en)

    def _start_plan(
        self, turn: _Turn, made: GenerationResult, sections: list[RetrievedSection]
    ) -> TurnResult:
        by_id = {s.section_id: s for s in sections}
        used = dict.fromkeys(
            [*made.answer_section_ids, *(i for s in made.steps for i in s.citation_section_ids)]
        )
        sources = {i: self._citation(turn, by_id[i]) for i in used}
        turn.memory["sources"] = {i: c.model_dump(mode="json", exclude_none=True) for i, c in sources.items()}
        turn.memory["plan"] = [s.model_dump(mode="json") for s in made.steps]
        turn.memory |= {"shown": 0, "answer": made.answer}
        lead = made.answer
        brands = {b for i in used for b in (by_id[i].brand_ids or ["*"])}
        if not turn.slots.brand_id and len(brands) == 1 and "*" not in brands:
            name = next((b.name for b in self.catalog.brands(None) if b.brand_id == next(iter(brands))), None)
            if name and name.lower() not in lead.lower():
                lead = f"{lead} {turn.t['only_brand'].format(brand=name)}".strip()
        if safety.technician_work(made.answer):  # the steps pass the gate one by one, this text does not
            lead = f"{lead} {turn.t['technician_part']}".strip()
        return self._guide(turn, lead, made.answer_section_ids)

    # ------------------------------------------------------------------ GUIDE and VERIFY
    def _guide(self, turn: _Turn, lead: str = "", lead_ids: list[str] = ()) -> TurnResult:
        """Show the next step of the plan (row 14), or end when none is left or allowed (rows 15 and 19)."""
        memory, sources = turn.memory, turn.memory.get("sources", {})
        numbers: dict[str, str] = {}  # document -> its number in this reply
        shown: dict[str, str] = {}  # document -> the first section used

        def cite(ids) -> str:  # two sections of one document are one source for the reader
            docs = list(dict.fromkeys(sources[i]["document_id"] for i in ids))
            for d, i in zip([sources[i]["document_id"] for i in ids], ids, strict=True):
                shown.setdefault(d, i)
                numbers.setdefault(d, f"c{len(numbers) + 1}")
            return "".join(f"[{numbers[d]}]" for d in docs)

        def citations() -> list[Citation]:
            return [Citation(**sources[shown[d]] | {"citation_id": n}) for d, n in numbers.items()]

        head = f"{lead} {cite(lead_ids)}".strip()
        plan = memory["plan"]
        if memory["shown"] >= len(plan):
            if lead:  # a question that needs no action
                return self._reply(
                    turn, "info", "VERIFY", head, citations=citations(), choices=self._outcome(turn, "info_")
                )
            return self._end(
                turn, "escalated", "ESCALATED", "causes_exhausted", turn.t["exhausted"]
            )  # row 19
        step = plan[memory["shown"]]
        try:
            decision = self.gate.check_step(
                StepCandidate(**{k: v for k, v in step.items() if k != "citation_section_ids"}), turn.slots
            )
        except Exception:  # noqa: BLE001  fail closed (G3)
            log.exception("safety gate failed")
            return self._safety_error(turn)
        turn.decisions.append(decision)
        if decision.decision not in ("ALLOW", "ALLOW_WITH_WARNING"):  # row 15: the step itself is never shown
            text = "\n\n".join(p for p in (head, self._say(turn, decision)) if p)
            return self._end(turn, "escalated", "ESCALATED", "technician_only_step", text, citations())
        self._warn(turn, decision)
        memory["shown"] += 1
        total = sum(s["safety_level"] != "technician_only" for s in plan)
        marks = cite(step["citation_section_ids"])
        body = turn.t["step"].format(n=memory["shown"], text=f"{step['text']} {marks}")
        return self._reply(
            turn,
            "step",
            "VERIFY",
            f"{head}\n\n{body}".strip(),
            step=Step(
                step_id=step["step_id"],
                index=memory["shown"],
                total=max(total, memory["shown"]),
                text=step["text"],
                safety_level="caution" if decision.decision == "ALLOW_WITH_WARNING" else "safe",
                citation_ids=re.findall(r"c\d+", marks),
            ),
            citations=citations(),
            choices=self._outcome(turn, "", more=memory["shown"] < total),
        )

    # ------------------------------------------------------------------ questions
    def _may_ask(self, turn: _Turn, target: str) -> bool:
        asked = turn.memory["asked"]
        return target not in asked and len(asked) < MAX_QUESTIONS

    def _ask(self, turn: _Turn, target: str, state: str) -> TurnResult:
        turn.memory["asked"] = [*turn.memory["asked"], target]
        vi = turn.memory["language"] == "vi"
        options: list[tuple[str, str]] = []
        if target == "category_id":
            options = [
                (c.category_id, c.name.vi if vi else c.name.en or c.name.vi)
                for c in self.catalog.categories()
                if c.category_id in MAIN_CATEGORIES
            ]
        elif target == "brand_id":
            options = [(b.brand_id, b.name) for b in self.catalog.brands(turn.slots.category_id)[:MAX_BRANDS]]
        choices = [Choice(id=f"{SLOT_PREFIX}{target}:{value}", label=label) for value, label in options]
        if target in ("brand_id", "model_id", "error_code_id"):
            label = turn.t[{"error_code_id": "none", "brand_id": "other_brand"}.get(target, "unknown")]
            choices.append(Choice(id=f"{SLOT_PREFIX}{target}:", label=label))
        return self._reply(turn, "question", state, turn.t[f"ask_{target}"], choices=choices or None)

    def _described(self, problem: str) -> bool:
        """Two words that are neither filler nor the name of a machine or a brand."""
        words = analyze.WORD.findall(detect.without_devices(analyze.fold(analyze.normalize(problem))))
        return sum(w not in FILLER and w not in self._brands and not w.isdigit() for w in words) >= 2

    def _shared_code(self, problem: str, slots: Slots) -> bool:
        vocab = getattr(self.retriever, "vocab", None)
        codes = detect.detect(problem, vocab)["error_code_ids"] if vocab else set()
        return len({c for c in codes if slots.category_id in (None, c.split(":")[1])}) > 1

    # ------------------------------------------------------------------ replies
    @staticmethod
    def _outcome(turn: _Turn, prefix: str, more: bool = False) -> list[Choice]:
        """`more`: a step is left, so "not yet" reads as "next step"."""
        no = "next_step" if more else f"{prefix}not_resolved"
        return [
            Choice(id="resolved", label=turn.t[f"{prefix}resolved"]),
            Choice(id="not_resolved", label=turn.t[no]),
        ]

    def _citation(self, turn: _Turn, s: RetrievedSection) -> Citation:
        own = s.section_id.startswith(f"{s.document_id}#")  # not a team card, whose text is a summary
        return Citation(
            citation_id="c0",
            heading_path=s.heading_path[1:] if own and len(s.heading_path) > 1 else None,
            section_id=s.section_id,
            document_id=s.document_id,
            title=s.title,
            page=s.page,
            url=s.url,
            source_type=s.source_type,
            trust_level=s.trust_level,
            attribution=turn.t["ifixit"] if s.source_type == "ifixit_guide" else None,
        )

    @staticmethod
    def _say(turn: _Turn, decision: SafetyDecision) -> str:
        return safety_message(decision.message_key, turn.memory["language"])

    def _warn(self, turn: _Turn, decision: SafetyDecision) -> None:
        if decision.decision == "ALLOW_WITH_WARNING":
            hazard = decision.hazards[0] if decision.hazards else "uncertain_risk"
            turn.warnings[decision.message_key] = SafetyWarning(
                rule_id=decision.rule_ids[0], hazard=hazard, message=self._say(turn, decision)
            )

    def _abstain(self, turn: _Turn, reason: str = "") -> TurnResult:
        text = f"{reason}\n\n{turn.t['abstain']}" if reason else turn.t["abstain"]
        return self._end(turn, "abstain", "ESCALATED", "insufficient_evidence", text)

    def _safety_error(self, turn: _Turn) -> TurnResult:
        text = safety_message("escalate_safety_error", turn.memory["language"])
        return self._end(turn, "escalated", "ESCALATED", "safety_error", text)

    def _end(self, turn, kind, state, reason, text, citations=()) -> TurnResult:
        support = self.catalog.describe(turn.slots).support
        info = EscalationInfo(reason=reason, support=support) if reason else None
        return self._reply(turn, kind, state, text, citations=list(citations), escalation=info)

    def _reply(self, turn: _Turn, kind: str, state: str, text: str, **fields) -> TurnResult:
        order = safety.ORDER
        strict = max(turn.decisions, key=lambda d: order.index(d.decision), default=None)
        reply = AssistantReply(
            kind=kind,
            state=state,
            message=text,
            warnings=[] if kind == "blocked" else list(turn.warnings.values()),
            safety=SafetyOutcome(
                decision=strict.decision if strict else "ESCALATE", rule_ids=strict.rule_ids if strict else []
            ),
            slots=turn.slots,
            degraded=list(dict.fromkeys(turn.degraded)),
            **{"citations": []} | fields,
        )
        return TurnResult(
            reply=reply,
            new_state=state,
            slots=turn.slots,
            agent_memory=turn.memory,
            retrieval_traces=turn.traces,
            safety_decisions=turn.decisions,
            llm_calls=turn.calls,
        )
