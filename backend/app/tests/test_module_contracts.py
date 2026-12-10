"""Every module fixture loads into its DTO, so a renamed field breaks CI (module-interfaces.md §9).
Every mock satisfies its Protocol."""

from __future__ import annotations

import pytest

from app.core.settings import FIXTURES_DIR
from app.core.types import Slots, load_fixture
from app.modules.agent.interface import SessionState, TurnRequest, TurnResult
from app.modules.agent.mock import MockAgent
from app.modules.ocr.interface import OcrResult
from app.modules.ocr.mock import MockOcrEngine
from app.modules.rag.interface import GenerationResult
from app.modules.rag.mock import MockGenerator
from app.modules.retrieval.interface import Filters, SearchResult
from app.modules.retrieval.mock import MockRetriever
from app.modules.safety.interface import SafetyDecision, StepCandidate
from app.modules.safety.mock import MockSafetyGate

DTOS = {
    "turn_result": TurnResult,
    "safety_decision": SafetyDecision,
    "search_result": SearchResult,
    "generation_result": GenerationResult,
    "ocr_result": OcrResult,
}
FILES = sorted((FIXTURES_DIR / "modules").glob("*.json"))


def test_fixture_folder_found():
    assert len(FILES) >= 9


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_fixture_matches_dto(path):
    load_fixture(DTOS[path.stem.split(".")[0]], path.stem)


def test_mocks():
    slots = Slots(category_id="washer")
    assert MockSafetyGate().check_input("ổ cắm có tia lửa", slots).decision == "BLOCK"
    step = StepCandidate(step_id="s", text="t", safety_level="safe", hazards=[], card_id=None)
    assert MockSafetyGate().check_step(step, slots).check == "step"
    found = MockRetriever().search("không vắt", Filters(category_id="washer"), k=1)
    assert len(found.sections) == 1 and found.trace.filters.category_id == "washer"
    gen = MockGenerator()
    assert gen.assess_evidence("q", found.sections).verdict == "SUFFICIENT"
    assert gen.generate_steps("unbalanced_load", found.sections, slots, done_step_ids=[]).steps
    assert MockOcrEngine().extract(b"", slots).status == "uncertain"
    state = SessionState(session_id="s", fsm_state="IDENTIFY", slots=Slots(), history=[], agent_memory={})
    assert MockAgent().handle_turn(state, TurnRequest(message="không vắt")).reply.kind == "question"
