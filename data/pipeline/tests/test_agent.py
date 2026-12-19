from pipeline.agent import MAX_QUESTIONS, run
from pipeline.simulator import SimUser


def slots_of(text):  # stub for detect.slot_filters
    return {k: v for k, v in {"category_id": "washer" if "washer" in text else None,
                              "brand_id": "lg" if "lg" in text else None}.items() if v}


def retriever(scores):
    calls = []

    def retrieve(text):
        calls.append(text)
        return [(f"s{len(calls)}", scores[min(len(calls), len(scores)) - 1])]
    return retrieve, calls


def test_stops_after_two_questions_when_the_user_knows_nothing():
    retrieve, calls = retriever([0.1])
    out = run("it leaks", "en", retrieve, slots_of, SimUser({}, "en"), threshold=0.5)
    assert out["asked"] == ["category_id", "brand_id"] and len(out["asked"]) == MAX_QUESTIONS
    assert calls == ["it leaks"] and out["text"] == "it leaks"  # "I don't know" is not merged, no new retrieval
    assert out["replies"] == ["I don't know"] * 2 and out["retrievals"] == 1


def test_no_question_when_the_device_is_known_and_the_score_is_high():
    retrieve, calls = retriever([0.9])
    out = run("washer leaks", "en", retrieve, slots_of, SimUser({"brand_id": "lg"}, "en"), threshold=0.5)
    assert out["asked"] == [] and out["ranked"] == [("s1", 0.9)] and len(calls) == 1


def test_reply_is_merged_and_retrieved_again_until_the_score_is_high():
    retrieve, calls = retriever([0.1, 0.9])
    out = run("washer leaks", "en", retrieve, slots_of, SimUser({"brand_id": "lg"}, "en"), threshold=0.5)
    assert out["asked"] == ["brand_id"] and out["text"] == "washer leaks lg" and out["replies"] == ["lg"]
    assert calls == ["washer leaks", "washer leaks lg"] and out["ranked"] == [("s2", 0.9)] and out["retrievals"] == 2


def test_the_device_is_asked_for_even_when_the_score_is_high():
    retrieve, _ = retriever([0.9])
    out = run("it leaks", "en", retrieve, slots_of, SimUser({"category_id": "washer"}, "en"), threshold=0.5)
    assert out["asked"] == ["category_id"] and out["text"] == "it leaks washer"


def test_wording_counts_repeated_words_and_register_changes():
    from pipeline.agent import wording

    convs = [{"q": {"text": t, "language": "vi"}, "facts": {"lookup": {"category_id": w}}}
             for t, w in [("bị chớp hình", "tivi"), ("aqua ko vao nuoc", "may giat"), ("ngăn đá", "tủ lạnh")]]
    rows = [{"asked": ["category_id"], "replies": [r]} for r in ["Là tivi.", "Máy giặt.", "không biết"]]
    assert wording(convs, rows) == ("LLM user, replies to the device question (ask-always, every set): 2; they "
                                    "repeat the lookup user's words (case and diacritics ignored) in 2. Of the 2 "
                                    "Vietnamese ones, 0 drop the diacritics of an accented first turn and 1 add "
                                    "diacritics to an unaccented one.\n")
