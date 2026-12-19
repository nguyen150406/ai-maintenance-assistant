import json

from pipeline.detect import Vocab
from pipeline.simulator import UNKNOWN, SimUser, in_words, knows, remove_slot

Q = {"query_id": "q1", "text": "máy giặt samsung báo 5C, đồ vẫn ngập nước", "language": "vi",
     "category_id": "washer", "brand_id": "samsung", "error_code": "5C", "error_code_id": "samsung:washer:5C"}
NAMES = {"category_id": {"washer": {"vi": "Máy giặt", "en": "Washing machine"}}, "brand_id": {"samsung": "Samsung"}}


def vocab(tmp_path):
    rows = {
        "brands": [{"brand_id": "lg", "name": "LG"}, {"brand_id": "samsung", "name": "Samsung"}],
        "error_codes": [{"error_code_id": "samsung:washer:5C", "brand_id": "samsung", "code": "5C"}],
        "models": [],
    }
    for name, items in rows.items():
        (tmp_path / f"{name}.jsonl").write_text("".join(json.dumps(i) + "\n" for i in items), encoding="utf-8")
    return Vocab(tmp_path)


def test_remove_one_slot_per_variant(tmp_path):
    v = vocab(tmp_path)
    brand = remove_slot(Q, "brand_id", v)
    assert brand["text"] == "máy giặt báo 5C, đồ vẫn ngập nước"
    assert brand["hidden_facts"] == {"brand_id": "samsung"} and brand["removed"] == {"brand_id": "samsung"}
    category = remove_slot(Q, "category_id", v)
    assert category["text"] == "samsung báo 5C, đồ vẫn ngập nước"
    assert category["hidden_facts"] == {"category_id": "washer"} and category["removed"] == {"category_id": "máy giặt"}
    code = remove_slot({**Q, "hidden_facts": {"detail": "cửa trên"}}, "error_code_id", v)
    assert code["text"] == "máy giặt samsung báo, đồ vẫn ngập nước" and code["removed"] == {"error_code_id": "5C"}
    assert code["hidden_facts"] == {"detail": "cửa trên", "error_code_id": "samsung:washer:5C"}  # kept with the query's own
    assert code["origin"] == "derived" and code["variant"] == "minus-code"
    implied = remove_slot({**Q, "text": "samsung báo 5C"}, "error_code_id", v)  # the gold device is not in the turn
    assert implied["text"] == "samsung báo"
    assert implied["hidden_facts"] == {"category_id": "washer", "error_code_id": "samsung:washer:5C"}


def test_unclean_removals_are_skipped(tmp_path):
    v = vocab(tmp_path)
    assert remove_slot({**Q, "text": "samsung báo 5C"}, "category_id", v) is None  # the slot is not in the text
    assert remove_slot({**Q, "text": "máy giặt samsung, samsung báo 5C"}, "brand_id", v) is None  # stated twice
    assert remove_slot({**Q, "text": "samsung"}, "brand_id", v) is None  # nothing would be left


def test_lookup_user_answers_only_what_it_holds():
    facts = in_words({"category_id": "washer", "brand_id": "samsung", "error_code_id": "samsung:washer:5C",
                      "detail": "cửa trên"}, "vi", NAMES)
    assert facts == {"category_id": "máy giặt", "brand_id": "Samsung", "error_code_id": "5C", "detail": "cửa trên"}
    user = SimUser({"brand_id": "Samsung"}, "vi")
    assert user.answer("brand_id") == "Samsung"
    assert user.answer("error_code_id") == UNKNOWN["vi"] and user.answer(None, "máy kêu thế nào?") == UNKNOWN["vi"]
    assert not knows("Không biết.") and not knows(UNKNOWN["en"]) and knows("của Samsung ạ")


class StubLLM:
    def __init__(self, content):
        self.content, self.calls = content, []

    def chat(self, messages, **params):
        self.calls.append((messages, params))
        return {"content": self.content}


def test_llm_user_phrases_one_fact_and_is_not_called_for_what_it_does_not_hold():
    llm = StubLLM("  Dạ máy\nSamsung ạ ")
    user = SimUser({"brand_id": "Samsung", "detail": "cửa trên"}, "vi", llm, first_turn="máy giặt báo 5C", seed=3)
    assert user.answer("brand_id", "Thiết bị của hãng nào?") == "Dạ máy Samsung ạ"
    (messages, params), = llm.calls
    assert "- brand: Samsung" in messages[1]["content"] and "cửa trên" not in messages[1]["content"]  # only what was asked
    assert "máy giặt báo 5C" in messages[1]["content"] and "Thiết bị của hãng nào?" in messages[1]["content"]
    assert UNKNOWN["vi"] in messages[0]["content"] and params["metadata"] == {"user_id": "a1-simulated-user-seed-3"}
    assert user.answer("error_code_id", "Mã lỗi?") == UNKNOWN["vi"] and len(llm.calls) == 1  # no call
    assert user.answer(None, "Máy cửa trên hay cửa ngang?") == "Dạ máy Samsung ạ"  # free-form: all the facts
    assert "cửa trên" in llm.calls[1][0][1]["content"]
    assert SimUser({"brand_id": "Samsung"}, "en", StubLLM("")).answer("brand_id", "Brand?") == UNKNOWN["en"]  # refusal
