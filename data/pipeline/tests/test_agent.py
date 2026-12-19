from pipeline.agent import MAX_QUESTIONS, run
from pipeline.simulator import SimUser


def slots_of(text):  # stub for detect.slot_filters
    return {k: v for k, v in {"category_id": "washer" if "washer" in text else None,
                              "brand_id": "lg" if "lg" in text else None}.items() if v}


def retriever(scores):
    calls = []

    def retrieve(text):
        calls.append(text)
        return [f"s{len(calls)}"], scores[min(len(calls), len(scores)) - 1]
    return retrieve, calls


def test_stops_after_two_questions_when_the_user_knows_nothing():
    retrieve, calls = retriever([0.1])
    out = run("it leaks", "en", retrieve, slots_of, SimUser({}, "en"), threshold=0.5)
    assert out["asked"] == ["category_id", "brand_id"] and len(out["asked"]) == MAX_QUESTIONS
    assert calls == ["it leaks"] and out["text"] == "it leaks"  # "I don't know" is not merged, no new retrieval


def test_no_question_when_the_device_is_known_and_the_score_is_high():
    retrieve, calls = retriever([0.9])
    out = run("washer leaks", "en", retrieve, slots_of, SimUser({"brand_id": "lg"}, "en"), threshold=0.5)
    assert out["asked"] == [] and out["ranked"] == ["s1"] and len(calls) == 1


def test_reply_is_merged_and_retrieved_again_until_the_score_is_high():
    retrieve, calls = retriever([0.1, 0.9])
    out = run("washer leaks", "en", retrieve, slots_of, SimUser({"brand_id": "lg"}, "en"), threshold=0.5)
    assert out["asked"] == ["brand_id"] and out["text"] == "washer leaks lg"
    assert calls == ["washer leaks", "washer leaks lg"] and out["ranked"] == ["s2"]
    assert out["questions"] == ["Which brand is it?"]
