import json

from pipeline.detect import Vocab
from pipeline.slots_llm import categories, changed, prompt, validate


def vocab(tmp_path):
    rows = {
        "brands": [{"brand_id": "lg", "name": "LG"}, {"brand_id": "samsung", "name": "Samsung"}],
        "categories": [{"category_id": "washer", "name": {"vi": "Máy giặt", "en": "Washing machine"}}],
        "error_codes": [{"error_code_id": "lg:washer:0E", "brand_id": "lg", "category_id": "washer", "code": "0E"},
                        {"error_code_id": "lg:washer:RED-BLINK-2", "brand_id": "lg", "category_id": "washer",
                         "code": "RED-BLINK-2"},
                        {"error_code_id": "samsung:washer:5C", "brand_id": "samsung", "category_id": "washer",
                         "code": "5C"}],
        "models": [{"model_id": "samsung:ww90t554daw", "brand_id": "samsung", "category_id": "washer",
                    "model_code": "WW90T554DAW", "variants": []}],
    }
    for name, items in rows.items():
        (tmp_path / f"{name}.jsonl").write_text("\n".join(json.dumps(r) for r in items) + "\n", encoding="utf-8")
    return Vocab(tmp_path), categories(tmp_path)


def test_validate_keeps_only_the_vocabulary(tmp_path):
    v, cats = vocab(tmp_path)
    reply = lambda **d: json.dumps({"category_id": None, "brand_id": None, "error_code": None, "model_code": None, **d})
    # unknown brand dropped, the rest kept
    assert validate(reply(category_id="washer", brand_id="electrolux"), v, cats) == {"category_id": "washer"}
    # code normalised (case, spaces) and resolved to its id; text around the JSON is ignored
    assert validate("Here: " + reply(brand_id="LG", error_code=" 0e "), v, cats) == {
        "brand_id": "lg", "error_code_id": "lg:washer:0E"}
    assert validate(reply(error_code="red-blink-2"), v, cats) == {"error_code_id": "lg:washer:RED-BLINK-2"}
    # a code of another brand than the stated one is dropped, not trusted
    assert validate(reply(brand_id="samsung", error_code="0E"), v, cats) == {"brand_id": "samsung"}
    assert validate(reply(model_code="ww90t554daw"), v, cats) == {"model_id": "samsung:ww90t554daw"}
    # all null, or not JSON at all: no filter
    assert validate(reply(), v, cats) is None
    assert validate("no idea", v, cats) is None


def test_prompt_lists_the_vocabulary(tmp_path):
    v, cats = vocab(tmp_path)
    p = prompt("may giat lg bao OE", v, cats)
    assert "lg, washer: 0E, RED-BLINK-2" in p and "washer: Máy giặt / Washing machine" in p and "may giat lg bao OE" in p


def test_changed_lists_queries_whose_ndcg_differs(tmp_path):
    rec = lambda scores: json.dumps({"per_query": {q: {"ndcg@10": v} for q, v in scores.items()}})
    (tmp_path / "g5-minilm-stage.xl.dev.json").write_text(rec({"a": 0.5, "b": 0.7}))
    (tmp_path / "q1-llm.xl.dev.json").write_text(rec({"a": 0.5, "b": 0.9}))
    (tmp_path / "g5-minilm-stage.dev.json").write_text(rec({"a": 0.5}))  # dev without the system: left out
    assert changed(tmp_path) == {"xl": ["b"]}
