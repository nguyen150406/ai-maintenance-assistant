import json

import pytest

from pipeline.steps import parse, reply_language, unreported_codes


def reply(**fields) -> str:
    step = {"text": "Vệ sinh lưới lọc [1].", "sources": [1], "technician": False, "power_off": True}
    return "```json\n" + json.dumps({"answerable": True, "ask": None, "answer": "Lưới lọc bị tắc.",
                                     "answer_sources": [1, 9], "steps": [step], **fields}) + "\n```"


def test_only_cited_steps_are_kept():
    got = parse(reply(steps=[{"text": "Có nguồn", "sources": [2]}, {"text": "Bịa", "sources": [7]}, {"text": "Trống"}]), 2)
    assert [s["text"] for s in got["steps"]] == ["Có nguồn"] and got["dropped"] == 2
    assert got["answer_sources"] == [1]  # 9 is not a passage


def test_markers_are_removed_and_flags_need_true():
    step = parse(reply(), 1)["steps"][0]
    assert step == {"text": "Vệ sinh lưới lọc.", "sources": [1], "technician": False, "power_off": True}


def test_abstention_keeps_the_reason_and_no_step():
    got = parse(reply(answerable=False, ask="brand", answer="Chưa rõ hãng.", answer_sources=[]), 1)
    assert (got["answerable"], got["ask"], got["answer"], got["steps"]) == (False, "brand", "Chưa rõ hãng.", [])


def test_an_uncited_answer_is_not_shown():
    assert parse(reply(answer_sources=[]), 1)["answer"] == ""
    assert not parse(reply(answer_sources=[], steps=[]), 1)["answerable"]


@pytest.mark.parametrize("raw", ["", "Xin lỗi", "[1, 2]", "{broken"])
def test_a_reply_without_an_object_raises(raw):
    with pytest.raises(ValueError):
        parse(raw, 3)


@pytest.mark.parametrize("text, lang", [
    ("Máy giặt LG báo lỗi OE", "vi"), ("may giat khong vat", "vi"), ("E4?", "vi"), ("LG 5E", "vi"),
    ("My washer does not spin", "en")])
def test_reply_language(text, lang):
    assert reply_language(text) == lang


def test_a_code_counts_only_when_it_is_stated_and_was_not_reported():
    codes_in = lambda t: {c for c in ("Er OFF", "5C") if c in t}
    said = ["Tủ lạnh LG hiện mã Er OFF.", "Nếu màn hình hiện Er OFF thì tắt chế độ trưng bày.", "Mã 5C là lỗi xả."]
    assert unreported_codes("tủ lạnh lg không lạnh, trước báo 5C", said, codes_in) == said[:1]
