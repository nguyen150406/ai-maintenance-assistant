import json

from pipeline.build import build
from pipeline.detect import (
    Vocab,
    categories,
    code_tokens,
    crossing,
    detect,
    slot_filters,
)
from pipeline.evaluate import System, boost
from pipeline.search import Index
from pipeline.tests.conftest import CONFIG, fake_encoder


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


def test_categories_longest_name_and_accents():
    for text, want in {
        "quạt điều hòa không mát": "air_cooler", "robot hút bụi báo lỗi": "robot_vacuum", "may loc nuoc bi ri": "ro_purifier",
        "máy lọc không khí báo đèn đỏ": "air_purifier", "cây nước nóng lạnh không nóng": "water_dispenser",
        "bình nóng lạnh không nóng": "water_heater", "dishwasher not draining": "dishwasher",
        "tủ đông không lạnh": "freezer", "tu dong khong dong da": "freezer", "bàn là bị rỉ nước": "iron",
        "nồi chiên không dầu không nóng": "air_fryer", "quạt không quay": "fan", "my freezer is warm": "refrigerator",
    }.items():
        assert categories(text) == {want}, text
    for text in ("máy sấy tóc không nóng", "lò vi sóng không nóng", "microwave oven sparks", "bạn là ai",
                 "nó tự động tắt", "no tu dong tat", "đồ trong nhà bếp"):
        assert categories(text) == set(), text
    assert categories("tivi tự động tắt") == {"television"}
    assert categories("lưới lọc không khí của máy lạnh") == {"air_conditioner"}  # a strong word beats a weak one


def test_code_tokens():
    codes = {"F07": [], "E31": []}
    assert code_tokens("Do you know what F-07 means", codes) == {"F07"}
    assert code_tokens("hiện E3-1", codes) == {"E31"}
    assert code_tokens("Hitachi dùng 5 năm", {}) == set() and "5" in code_tokens("Hitachi báo lỗi 5", {})
    assert code_tokens("giặt 2-3 lần, chừa 2,5 cm", codes) == set() and "24" in code_tokens("máy lạnh báo mã 2-4", codes)
    assert code_tokens("MAY GIAT BAO E4", {}) == {"E4"}


def test_known_device_and_brand(tmp_path):
    v = vocab(tmp_path)
    ac = {"category_id": "air_conditioner"}
    assert slot_filters("quạt không quay", v) == {"category_id": "fan"}
    assert slot_filters("quạt không quay", v, ac) is None  # the fan of the air conditioner
    assert slot_filters("nó báo dE", v) is None  # LG's and Samsung's
    assert slot_filters("nó báo dE", v, {"brand_id": "lg"}) == {"error_code_id": "lg:washer:DE"}
    assert slot_filters("lg báo dE", v, ac) == {"brand_id": "lg"}  # a washer code says nothing about an air conditioner


def test_crossing_keeps_codes_numbers_and_brands(tmp_path):
    v = vocab(tmp_path)
    assert crossing("LG washer shows dE after 10 minutes", v) == "dE 10 lg"
    assert crossing("máy giặt không xả nước", v) == ""


def test_langfusion_limits_bm25_on_other_language_chunks(kb_root, tmp_path):
    index = Index(build(CONFIG, kb_root, tmp_path / "idx", encoder=fake_encoder()))
    q = {"query_id": "q", "text": "Samsung washer 5C drain", "language": "en"}

    def run(mode):
        cfg = {"retrievers": [{"mode": "bm25", "analyzer": "syllable+fold"}], "depth": 10,
               **({"langfusion": mode} if mode else {})}
        return {s for s, _ in System(cfg, index).run(q)}

    vi_table = "src:t-samsung-wm#s0001"  # Vietnamese code table that states 5C
    assert vi_table in run(None)
    assert vi_table not in run("drop") and "src:t-ifixit-wm#s0001" in run("drop")
    assert vi_table in run("tokens")  # reached through "5C" and "samsung" only
