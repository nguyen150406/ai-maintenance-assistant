"""The real agent, rules and vocabulary over a fixed search result and a scripted LLM (no model, no key)."""

from __future__ import annotations

import json

import pytest

from app.core.api_models import SlotsPatch
from app.core.settings import REPO_ROOT
from app.core.types import HistoryItem, Slots
from app.modules.agent.interface import AgentError, SessionState, TurnRequest
from app.modules.agent.service import RagAgent
from app.modules.devices.service import FileCatalog
from app.modules.llm.interface import ChatResponse, LlmUnavailable
from app.modules.rag.service import LlmGenerator
from app.modules.retrieval.interface import RetrievalTrace, RetrievedSection, SearchResult
from app.modules.retrieval.service import PipelineRetriever
from app.modules.safety.service import RuleSafetyGate

VOCAB = REPO_ROOT / "data" / "vocab"
STEPS = [
    {"text": "Mở cửa máy và dàn đều đồ giặt.", "sources": [1], "technician": False, "power_off": False},
    {"text": "Vệ sinh lưới lọc bơm xả.", "sources": [2], "technician": False, "power_off": True},
    {"text": "Gọi kỹ thuật viên kiểm tra dây curoa.", "sources": [2], "technician": True, "power_off": False},
]


def section(n: int, brands: list[str]) -> RetrievedSection:
    return RetrievedSection(
        section_id=f"src:doc#s000{n}",
        document_id="src:doc",
        rank=n,
        score=1.0,
        stage_scores={},
        title="Máy giặt không vắt",
        heading_path=["Máy giặt không vắt", "Cách xử lý"],
        page=None,
        url="https://example.com",
        source_type="official_support_article",
        trust_level="high",
        text="...",
        brand_ids=brands,
    )


class Retriever(PipelineRetriever):
    brands: list[str] = []

    def __init__(self):
        super().__init__(VOCAB, REPO_ROOT / "x.yaml", REPO_ROOT, "")
        self.searches = []

    def search(self, query, filters, k=10, round=0):
        self.searches.append((query, filters))
        sections = [section(n, self.brands) for n in (1, 2, 3)]
        trace = dict(
            rewritten_query=None, index_version="kb-test", config_hash="x", latency_ms={}, degraded=[]
        )
        top = [(s.section_id, s.score) for s in sections]
        return SearchResult(
            sections=sections,
            trace=RetrievalTrace(round=round, query=query, filters=filters, top=top, **trace),
        )

    def sections(self, section_ids):
        return [section(int(i[-1]), self.brands) for i in section_ids]


class Llm:
    def __init__(self):
        self.replies, self.prompts, self.notes = [], [], None
        self.reply = {"answerable": True, "answer": "Đồ giặt bị lệch.", "answer_sources": [1], "steps": STEPS}

    def chat(self, request):
        if request.purpose == "rag.notes" and self.notes:
            return ChatResponse(content=json.dumps(self.notes), model="scripted")
        self.prompts.append(request.messages)
        if isinstance(self.reply, Exception):
            raise self.reply
        return ChatResponse(content=json.dumps(self.reply), model="scripted")


class Chat:
    """Plays a session: keeps the state between turns the way `sessions` does."""

    def __init__(self):
        self.retriever, self.llm = Retriever(), Llm()
        self.agent = RagAgent(self.retriever, LlmGenerator(self.llm), RuleSafetyGate(), FileCatalog(VOCAB))
        self.state = SessionState(
            session_id="s", fsm_state="IDENTIFY", slots=Slots(), history=[], agent_memory={}
        )

    def __call__(self, message=None, choice=None, **slots):
        request = TurnRequest(
            message=message, choice_id=choice, confirmed_slots=SlotsPatch(**slots) if slots else None
        )
        r = self.agent.handle_turn(self.state, request)
        said = [HistoryItem(role="user", text=message or choice or "slots")]
        said += [HistoryItem(role="assistant", text=r.reply.message, kind=r.reply.kind)]
        self.state = SessionState(
            session_id="s",
            fsm_state=r.new_state,
            slots=r.slots,
            history=[*self.state.history, *said],
            agent_memory=json.loads(json.dumps(r.agent_memory)),  # it is stored as JSON
        )
        return r


@pytest.fixture
def chat() -> Chat:
    return Chat()


def test_steps_one_by_one_and_the_technician_step_is_never_shown(chat):
    first = chat("Máy giặt Samsung không vắt")
    reply = first.reply
    assert (reply.kind, first.new_state, reply.step.index, reply.step.total) == ("step", "VERIFY", 1, 2)
    assert reply.message == "Đồ giặt bị lệch. [c1]\n\nBước 1: Mở cửa máy và dàn đều đồ giặt. [c1]"
    assert first.slots.category_id == "washer" and first.slots.symptom_ids == ["washer.no_spin"]
    assert chat.retriever.searches[0][1].brand_id == "samsung"

    assert len(reply.citations) == 1 and reply.choices[1].label == "Chưa, sang bước tiếp theo"

    second = chat(choice="not_resolved").reply
    assert second.step.text == "Vệ sinh lưới lọc bơm xả." and second.step.safety_level == "caution"
    assert [w.rule_id for w in second.warnings] == ["SAF-STEP-002"]  # unplug first

    last = chat(choice="not_resolved")
    assert (last.reply.kind, last.new_state) == ("escalated", "ESCALATED")
    assert last.reply.escalation.reason == "technician_only_step" and "curoa" not in last.reply.message
    assert last.reply.escalation.support.hotline  # Samsung's, from the vocabulary
    assert len(chat.llm.prompts) == 1  # the plan was made once
    again = chat("máy còn kêu rất to nữa")  # row 24: the same problem goes on, and what was tried is known
    assert (again.new_state, again.reply.step.index) == ("VERIFY", 1)
    assert again.slots.brand_id == "samsung" and "vắt" in chat.retriever.searches[-1][0]
    assert "Already tried" in chat.llm.prompts[-1][-1].content


def test_writing_on_after_fixed_is_a_new_problem_of_the_same_machine(chat):  # row 23
    chat("Máy giặt Samsung báo lỗi 5C")
    assert chat(choice="resolved").new_state == "RESOLVED"
    r = chat("giờ máy kêu rất to khi chạy")
    assert (r.new_state, r.reply.step.index) == ("VERIFY", 1)
    assert (r.slots.category_id, r.slots.brand_id, r.slots.error_code_id) == ("washer", "samsung", None)
    assert "5c" not in chat.retriever.searches[-1][0].lower()


def test_a_brand_told_after_fixed_belongs_to_the_old_problem(chat):  # a real conversation, 2026-12-22
    chat("máy làm đá của tủ lạnh bị hư")
    assert chat(choice="resolved").new_state == "RESOLVED"
    r = chat("nhưng tủ lạnh tôi lại là tủ lạnh LG")
    assert r.slots.brand_id == "lg" and r.reply.kind == "step"
    assert (
        "máy làm đá" in chat.retriever.searches[-1][0]
    )  # it was lost, and the answer was about an error code


@pytest.mark.parametrize("text", ["vẫn chưa được bạn ơi", "nó vẫn không ra đá"])
def test_still_broken_after_fixed_goes_on_with_the_old_problem(chat, text):
    chat("máy làm đá của tủ lạnh LG bị hư")
    chat(choice="resolved")
    assert chat(text).new_state == "VERIFY" and "máy làm đá" in chat.retriever.searches[-1][0]


def test_small_talk_after_fixed(chat):
    chat("Máy giặt Samsung không vắt")
    chat(choice="resolved")
    assert chat("cảm ơn bạn nhé").new_state == "RESOLVED" and len(chat.llm.prompts) == 1
    r = chat("à còn chuyện này nữa")
    assert (r.reply.kind, r.new_state) == ("question", "IDENTIFY")  # asks instead of guessing


def test_an_answer_without_steps_that_did_not_help_asks_what_is_wrong(chat):  # row 25
    chat.llm.reply["steps"] = []
    assert chat("các dòng máy giặt LG thường hay có lỗi gì").reply.kind == "info"
    r = chat(choice="not_resolved")
    assert (r.reply.kind, r.new_state) == ("question", "IDENTIFY")


def test_a_safety_stop_cannot_be_reopened(chat):
    assert chat("ổ cắm máy giặt có tia lửa").new_state == "BLOCKED"
    with pytest.raises(AgentError):
        chat("còn cách nào không")


@pytest.mark.parametrize(
    "text, kind, key",
    [
        ("ổ cắm máy giặt có tia lửa", "blocked", "safety_block"),
        ("my fridge door gives me an electric shock", "blocked", "safety_block"),
        ("tự nạp gas máy lạnh thế nào", "escalated", "technician_only_step"),
    ],
)
def test_danger_ends_the_session_before_search_and_llm(chat, text, kind, key):
    r = chat(text)
    assert (r.reply.kind, r.reply.escalation.reason) == (kind, key)
    assert not chat.retriever.searches and not chat.llm.prompts


def test_a_dangerous_symptom_picked_from_the_list_is_checked_too(chat):
    r = chat(category_id="television", symptom_ids=["television.burning_smell"])
    assert r.reply.kind == "blocked"


def test_safety_gate_error_fails_closed(chat):
    chat.agent.gate.check_input = lambda *a: 1 / 0
    r = chat("Máy giặt không vắt")
    assert r.reply.escalation.reason == "safety_error" and not chat.retriever.searches


def test_asks_for_the_device_then_the_problem(chat):
    r = chat("nó bị hỏng rồi")
    assert (r.reply.kind, r.new_state) == ("question", "IDENTIFY")
    assert "slot:category_id:washer" in [c.id for c in r.reply.choices]
    r = chat(choice="slot:category_id:washer")
    assert r.reply.kind == "question" and r.slots.category_id == "washer" and not r.reply.choices
    assert chat("không vắt được").reply.kind == "step"
    assert chat.retriever.searches[0][0].startswith("Máy giặt ")  # what was picked is part of the query


def test_a_code_of_two_brands_needs_the_brand(chat):
    r = chat("máy giặt cứ hiện dE")  # Samsung and LG both have it
    assert r.reply.kind == "question" and r.reply.choices[-1].id == "slot:brand_id:"
    assert chat(choice="slot:brand_id:").reply.kind == "step"  # "I don't know" is an answer


def test_not_enough_evidence_asks_once_then_abstains(chat):
    chat.llm.reply = {"answerable": False, "ask": "brand", "answer": "Mình chưa có hướng dẫn.", "steps": []}
    r = chat("máy giặt dừng giữa chừng khi đang chạy")
    assert (r.reply.kind, r.new_state) == ("question", "DIAGNOSE")
    r = chat(choice="slot:brand_id:lg")
    assert r.reply.kind == "question"  # the error code is still unknown
    r = chat(choice="slot:error_code_id:")
    assert (r.reply.kind, r.reply.escalation.reason) == ("abstain", "insufficient_evidence")
    assert r.reply.message.startswith("Mình chưa có hướng dẫn.")


def test_llm_down_shows_sources_only(chat):
    chat.llm.reply = LlmUnavailable("timeout")
    r = chat("Máy giặt không vắt").reply
    assert (r.kind, r.degraded, len(r.citations)) == ("info", ["llm_unavailable"], 3)


def test_one_brand_sources_are_named(chat):
    chat.retriever.brands = ["samsung"]
    assert "Samsung" in chat("Máy giặt không vắt").reply.message


def test_an_answer_that_asks_for_technician_work_says_who_does_it(chat):
    note = "việc của thợ"
    assert note not in chat("Máy giặt không vắt").reply.message
    chat.llm.reply = {**chat.llm.reply, "answer": "Hãy kiểm tra và thay bo mạch chính."}
    assert note in chat("Tủ lạnh không lạnh").reply.message


def test_typed_outcomes_and_new_facts(chat):
    chat("Máy giặt không vắt")
    assert chat("vẫn không được").reply.step.index == 2
    assert chat("ừ").reply.message == "Sau khi làm bước vừa rồi, thiết bị đã hoạt động bình thường chưa?"
    r = chat("máy còn kêu rất to khi chạy nữa")
    assert r.reply.step.index == 1 and "Already tried" in chat.llm.prompts[-1][-1].content
    assert chat("được rồi cảm ơn").new_state == "RESOLVED"


def test_another_device_starts_a_new_problem(chat):
    chat("Máy giặt Samsung không vắt")
    r = chat("tủ lạnh nhà mình không lạnh nữa")
    assert (r.slots.category_id, r.slots.brand_id) == ("refrigerator", None)
    assert "vắt" not in chat.retriever.searches[-1][0]


def test_turn_limit(chat):
    chat.llm.reply["steps"] = [STEPS[0]] * 6
    chat("Máy giặt không vắt")
    for _ in range(10):
        r = chat("ừ")
    assert r.new_state == "VERIFY"
    assert chat("ừ").reply.escalation.reason == "turn_limit"
    assert chat("máy vẫn không vắt").new_state == "VERIFY"  # writing on starts the count again


def test_english_session(chat):
    r = chat("My washer does not spin at all").reply
    assert "Write in English" in chat.llm.prompts[0][-1].content and r.choices[0].label == "It works now"
    assert r.message.split("\n\n")[1].startswith("Step 1:")


# ---- what a later message does (A4): the notes call is scripted, the rest is the real agent


def notes(kind, problem="", question=None):
    return {"kind": kind, "problem": problem, "question": question}


def test_a_corrected_brand_replaces_the_old_one_everywhere(chat):
    chat("Máy giặt Samsung không vắt")
    chat.llm.notes = notes("fact", "Máy giặt LG không vắt")
    r = chat("à nhầm, máy là LG chứ không phải Samsung")
    query, filters = chat.retriever.searches[-1]
    assert (filters.brand_id, r.slots.brand_id, query) == ("lg", "lg", "Máy giặt LG không vắt")
    assert "Samsung" not in chat.llm.prompts[-1][-1].content


def test_a_correction_wins_over_an_earlier_pick_from_the_list(chat):
    chat("Máy giặt không vắt", brand_id="samsung")
    chat.llm.notes = notes("fact", "Máy giặt LG không vắt")
    assert chat("xin lỗi, máy LG mới đúng").slots.brand_id == "lg"


def test_a_question_about_a_step_keeps_the_place_in_the_plan(chat):
    chat("Máy giặt Samsung không vắt")
    before = chat.state.agent_memory
    chat.llm.notes = notes("question", question="Đồ giặt dàn thế nào cho đều?")
    chat.llm.reply |= {"answer": "Trải đồ quanh lồng giặt.", "steps": []}
    r = chat("dàn sao cho đều vậy bạn")
    assert (r.reply.kind, r.new_state, r.reply.message) == ("info", "VERIFY", "Trải đồ quanh lồng giặt. [c1]")
    assert r.agent_memory["plan"] == before["plan"] and r.agent_memory["shown"] == before["shown"] == 1
    assert "The step the user is on: Mở cửa máy" in chat.llm.prompts[-1][-1].content
    assert chat(choice="not_resolved").reply.step.index == 2


def test_a_brand_told_together_with_a_question_is_kept(chat):
    chat("Máy giặt không vắt")
    chat.llm.notes = notes("question", question="Lưới lọc của máy giặt Samsung ở đâu?")
    r = chat("máy Samsung nha, mà lưới lọc ở đâu vậy")
    assert (r.reply.kind, r.slots.brand_id) == ("info", "samsung")
    assert chat.retriever.searches[-1][1].brand_id == "samsung"


def test_an_answer_to_a_question_passes_the_safety_gate(chat):
    chat("Máy giặt Samsung không vắt")
    chat.llm.notes = notes("question", question="Kiểm tra bo mạch của máy giặt thế nào?")
    text = "Tháo vỏ máy và đo điện áp 220V trên bo mạch khi máy đang cắm điện."
    chat.llm.reply = {"answerable": True, "answer": text, "answer_sources": [1], "steps": []}
    r = chat("bo mạch kiểm tra sao")
    assert r.new_state == "ESCALATED" and "220V" not in r.reply.message


def test_not_done_yet_shows_the_same_step_and_done_goes_on(chat):
    chat("Máy giặt Samsung không vắt")
    asked, searched = len(chat.llm.prompts), len(chat.retriever.searches)
    chat.llm.notes = notes("later")
    assert chat("để tối về mình làm nhé").reply.step.index == 1
    chat.llm.notes = notes("done")
    assert chat("mình dàn đồ rồi mà vẫn vậy").reply.step.index == 2
    assert (len(chat.llm.prompts), len(chat.retriever.searches)) == (asked, searched)  # the plan is known


def test_everything_done_looks_for_what_is_left(chat):
    chat("Máy giặt Samsung không vắt")
    chat(choice="not_resolved")
    chat.state.agent_memory["plan"] = chat.state.agent_memory["plan"][:2]  # no technician step at the end
    chat.llm.notes = notes("done")
    chat.llm.reply = {"answerable": False, "answer": "", "answer_sources": [], "steps": []}
    r = chat("làm hết rồi, còn cách nào nữa không")
    prompt = chat.llm.prompts[-1][-1].content
    assert "- Mở cửa máy và dàn đều đồ giặt.\n- Vệ sinh lưới lọc bơm xả." in prompt
    assert (r.new_state, r.reply.escalation.reason) == ("ESCALATED", "causes_exhausted")


@pytest.mark.parametrize(
    "text", ["làm hết rồi bạn ơi", "mình chùi lưới lọc xong rồi", "hết rồi, còn cách nào nữa không"]
)
def test_the_steps_are_done_is_not_the_fault_is_gone(chat, text):
    chat("Máy giặt Samsung không vắt")
    chat.llm.notes = notes("done")
    assert chat(text).reply.step.index == 2


def test_a_new_problem_leaves_the_old_one_behind(chat):
    chat("Máy giặt Samsung báo lỗi 5C")
    chat.llm.notes = notes("new", "Tủ lạnh không lạnh")
    r = chat("mà cái tủ lạnh nhà mình cũng không lạnh nữa")
    assert (r.slots.category_id, r.slots.brand_id, r.slots.error_code_id) == ("refrigerator", None, None)
    assert chat.retriever.searches[-1][0] == "Tủ lạnh không lạnh"


def test_a_short_answer_to_a_question_needs_no_notes(chat):
    chat("không vắt được đồ")
    chat.llm.notes = notes("new", "must not be read")
    chat("là máy giặt ạ")
    assert chat.retriever.searches[-1][0] == "không vắt được đồ là máy giặt ạ"


def test_without_usable_notes_the_messages_are_joined_as_before(chat):
    chat("Máy giặt Samsung không vắt")
    chat.llm.notes = notes("fact", "Máy giặt Panasonic không vắt")  # nobody said Panasonic
    r = chat("máy còn kêu to")
    assert r.slots.brand_id == "samsung"
    assert chat.retriever.searches[-1][0] == "Máy giặt Samsung không vắt máy còn kêu to"
