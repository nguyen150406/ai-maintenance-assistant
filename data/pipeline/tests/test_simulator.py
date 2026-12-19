import json

from pipeline.detect import Vocab
from pipeline.simulator import UNKNOWN, SimUser, remove_slot

SYMPTOMS = {"washer.not_draining": {"label": {"vi": "Máy giặt không xả nước", "en": "Washer does not drain"}}}
Q = {"query_id": "q1", "text": "máy giặt samsung báo 5C, đồ vẫn ngập nước", "language": "vi",
     "category_id": "washer", "brand_id": "samsung", "error_code": "5C", "error_code_id": "samsung:washer:5C"}


def vocab(tmp_path):
    rows = {
        "brands": [{"brand_id": "lg", "name": "LG"}, {"brand_id": "samsung", "name": "Samsung"}],
        "error_codes": [{"error_code_id": "samsung:washer:5C", "brand_id": "samsung", "code": "5C",
                         "symptom_ids": ["washer.not_draining"]},
                        {"error_code_id": "lg:washer:0E", "brand_id": "lg", "code": "0E", "symptom_ids": []}],
        "models": [],
    }
    for name, items in rows.items():
        (tmp_path / f"{name}.jsonl").write_text("".join(json.dumps(i) + "\n" for i in items), encoding="utf-8")
    return Vocab(tmp_path)


def test_remove_one_slot_per_variant(tmp_path):
    v = vocab(tmp_path)
    brand = remove_slot(Q, "brand_id", v, SYMPTOMS)
    assert brand["text"] == "máy giặt báo 5C, đồ vẫn ngập nước" and brand["hidden_facts"] == {"brand_id": "samsung"}
    category = remove_slot(Q, "category_id", v, SYMPTOMS)
    assert category["text"] == "samsung báo 5C, đồ vẫn ngập nước" and category["hidden_facts"] == {"category_id": "máy giặt"}
    code = remove_slot(Q, "error_code_id", v, SYMPTOMS)
    assert code["text"] == "máy giặt samsung báo máy giặt không xả nước, đồ vẫn ngập nước"
    assert code["hidden_facts"] == {"error_code_id": "5C"} and code["origin"] == "derived"


def test_unclean_removals_are_skipped(tmp_path):
    v = vocab(tmp_path)
    no_symptom = {"query_id": "q2", "text": "máy giặt lg báo 0E", "language": "vi", "category_id": "washer",
                  "brand_id": "lg", "error_code": "0E", "error_code_id": "lg:washer:0E"}
    assert remove_slot(no_symptom, "error_code_id", v, SYMPTOMS) is None  # the vocabulary gives no symptom wording
    assert remove_slot({**Q, "text": "samsung báo 5C"}, "category_id", v, SYMPTOMS) is None  # slot not in the text
    assert remove_slot({**Q, "text": "máy giặt samsung, samsung báo 5C"}, "brand_id", v, SYMPTOMS) is None  # twice


def test_simulated_user_answers_only_what_it_holds():
    user = SimUser({"brand_id": "samsung"}, "vi")
    assert user.answer("brand_id") == "samsung"
    assert user.answer("error_code_id") == UNKNOWN["vi"] and user.answer(None) == UNKNOWN["vi"]
