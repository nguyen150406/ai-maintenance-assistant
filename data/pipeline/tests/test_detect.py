import json

from pipeline.detect import Vocab, detect, slot_filters
from pipeline.evaluate import boost


def vocab(tmp_path):
    rows = {
        "brands": [{"brand_id": "lg", "name": "LG"}, {"brand_id": "samsung", "name": "Samsung"}],
        "error_codes": [{"error_code_id": f"{b}:washer:{c}", "brand_id": b, "code": c}
                        for b, c in (("lg", "0E"), ("lg", "DE"), ("samsung", "DE"), ("samsung", "OFOF"), ("lg", "OFF"))],
        "models": [{"model_id": "samsung:ua55ku6400kxxv", "brand_id": "samsung", "model_code": "UA55KU6400KXXV"}],
    }
    for name, items in rows.items():
        (tmp_path / f"{name}.jsonl").write_text("".join(json.dumps(i) + "\n" for i in items), encoding="utf-8")
    return Vocab(tmp_path)


def test_detect_codes_models_and_brands(tmp_path):
    v = vocab(tmp_path)
    assert detect("may giat lg bao OE", v)["error_code_ids"] == set()  # misread 0E: left to dense
    assert detect("lg washer shows 0E", v)["error_code_ids"] == {"lg:washer:0E"}
    assert detect("máy giặt cứ hiện dE", v)["error_code_ids"] == {"lg:washer:DE", "samsung:washer:DE"}  # no brand
    assert detect("samsung máy giặt hiện dE", v)["error_code_ids"] == {"samsung:washer:DE"}
    assert detect("Samsung fridge shows OF OF", v)["error_code_ids"] == {"samsung:washer:OFOF"}
    assert detect("turn it off and on, the door of the lg", v)["error_code_ids"] == set()  # words, not codes
    found = detect("tivi UA55KU6400 tự tắt", v)  # partial model code; the model implies its brand
    assert found["model_ids"] == {"samsung:ua55ku6400kxxv"} and found["brand_ids"] == {"samsung"}


def test_boost_adds_and_reorders():
    ranked = [("a", 0.03), ("b", 0.02)]
    assert boost(ranked, {"b", "c"}, 0.02) == [("b", 0.04), ("a", 0.03), ("c", 0.02)]


def test_slot_filters(tmp_path):
    v = vocab(tmp_path)
    assert slot_filters("máy giặt samsung hiện dE", v) == {"category_id": "washer", "brand_id": "samsung",
                                                           "error_code_id": "samsung:washer:DE"}
    assert slot_filters("loi dieu hoa", v) == {"category_id": "air_conditioner"}  # no diacritics
    assert slot_filters("máy giặt cứ hiện dE", v) == {"category_id": "washer"}  # two brands' dE: no code slot
    assert slot_filters("tv hay tủ lạnh", v) is None  # two devices: no category slot
    assert slot_filters("nó không lên nguồn", v) is None
