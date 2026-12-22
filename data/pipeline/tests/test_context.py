"""The case notes: which replies can be used, and what the answer prompt shows."""
import json

from pipeline import context, steps
from pipeline.tests.test_detect import vocab

CASE = context.Case("washer does not spin", "washer Samsung", "DE", step="Open the filter.", done=["Move the load."])


def read(v, said="", **reply):
    return context.parse_notes("Sure: " + json.dumps(reply), CASE, f"Samsung washer DE does not spin {said}", v)


def test_the_problem_changes_only_with_a_fact_or_a_new_problem(tmp_path):
    v = vocab(tmp_path)
    assert read(v, "it is LG", kind="fact", problem=" LG washer\ndoes not spin ")["problem"] == "LG washer does not spin"
    assert read(v, kind="done", problem="something else") == {"kind": "done", "problem": CASE.problem, "question": None}
    assert read(v, kind="question", problem="", question="Where is the filter?")["question"] == "Where is the filter?"


def test_unusable_or_made_up_notes_are_refused(tmp_path):
    v = vocab(tmp_path)
    assert context.parse_notes("no json", CASE, "", v) is None and context.parse_notes("{broken}", CASE, "", v) is None
    assert read(v, kind="other", problem="x") is None and read(v, kind="new", problem="") is None
    assert read(v, kind="question", question=None) is None
    assert read(v, kind="fact", problem="LG washer does not spin") is None  # nobody said LG
    assert read(v, kind="fact", problem="Samsung washer shows OFOF") is None  # nor that code
    assert read(v, "it is LG", kind="fact", problem="LG washer shows DE")  # the code was said with the other brand


def test_a_clean_problem_uses_the_single_turn_prompt_and_the_other_kinds_show_the_notes():
    assert context.answer_messages(CASE, "fact", "[1] p", "en") == steps.messages(CASE.problem, "[1] p", "en")
    asked = context.answer_messages(CASE, "question", "[1] p", "en", "Where is it?")[1]["content"]
    assert "The step the user is on: Open the filter." in asked and "Question: Where is it?" in asked
    left = context.answer_messages(CASE, "done", "[1] p", "en")[1]["content"]
    assert "Steps done without success: \n- Move the load." in left and "Open the filter." not in left
