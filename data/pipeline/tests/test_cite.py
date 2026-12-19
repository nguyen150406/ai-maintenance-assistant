import json

from pipeline.cite import citation_grade, paired, repair, spread, summary, validate


def test_validate_valid_invalid_uncited_abstention():
    ok = validate("Lưới lọc bơm xả bị tắc [1]. Làm theo các bước sau:\n1. Ngắt điện. [2]\n2. Vặn nắp lọc ra [1][2].\n"
                  "Lưu ý an toàn: gọi kỹ thuật viên nếu phải tháo bo mạch.", 3)
    assert ok["ok"] and ok["cited"] == [1, 2] and ok["sentences"] == 3 and ok["coverage"] == 1.0

    form = validate("**Bước 1: Tháo lưới lọc**\nBước 2. Rửa lưới lọc dưới vòi nước [1].\n**Lưu ý:**\n"
                    "- Không dùng xà phòng.", 3)
    assert form["sentences"] == 2 and form["uncited"] == ["- Không dùng xà phòng."]  # titles and "Bước 2." are no facts

    section = validate("Vệ sinh lưới lọc bơm xả.\n\nNguồn: [1][3]", 3)  # section level: markers on the source line
    assert section["cited"] == [1, 3] and section["sentences"] == 1 and section["coverage"] == 0.0

    bad = validate("Kiểm tra ống xả [7]. Vệ sinh lưới lọc [1]. Máy sẽ tự chạy lại.", 3)
    assert bad["invalid"] == [7] and bad["cited"] == [1] and not bad["ok"]
    assert bad["uncited"] == ["Kiểm tra ống xả [7].", "Máy sẽ tự chạy lại."] and bad["coverage"] == round(1 / 3, 4)

    alone = validate(" [NO_ANSWER]\n", 3)
    assert alone["abstained"] and alone["ok"] and alone["cited"] == [] and alone["coverage"] is None
    more = validate("[NO_ANSWER]\nTài liệu không nói về hãng này, nhưng có thể thử vệ sinh lưới lọc [1].", 3)
    assert more["abstained"] and more["marker_first"] and not more["ok"] and more["cited"] == []  # text not checked
    late = validate("Tài liệu không nói về hãng này [1].\n\n[NO_ANSWER]", 3)  # a reason first, then the marker
    assert late["abstained"] and not late["marker_first"] and not late["ok"] and late["cited"] == []


def test_citation_grade_counts_cited_sections_only():
    rows = [{"grades": [2, 0, None], "cited": [1, 2, 3]}, {"grades": [1, 2], "cited": [1]}]
    assert citation_grade(rows) == {"citations": 4, "grade_ge1": 0.5, "grade2": 0.25, "unjudged": 1}


def test_repair_sends_the_findings_and_the_abstention_rule():
    class Fake:
        def chat(self, messages, **params):
            self.messages = messages
            return {"content": "[NO_ANSWER]"}

    llm, msgs = Fake(), [{"role": "user", "content": "q"}]
    answer = "Kiểm tra ống xả [7]. Máy sẽ tự chạy lại."
    assert repair(llm, msgs, answer, validate(answer, 3), 100) == {"content": "[NO_ANSWER]"}
    assert llm.messages[:2] == [msgs[0], {"role": "assistant", "content": answer}]
    ask = llm.messages[2]["content"]
    assert "[7]" in ask and "- Máy sẽ tự chạy lại." in ask and "đúng một dòng [NO_ANSWER]" in ask
    assert "nội dung khác. Nếu" not in ask  # that finding is for a marker with other text only
    marked = "[NO_ANSWER]\nThử vệ sinh lưới lọc [1]."
    repair(llm, msgs, marked, validate(marked, 3), 100)
    assert "nội dung khác. Nếu" in llm.messages[2]["content"]


def test_paired_and_summary_on_two_answer_files(tmp_path):
    def write(name, answers):
        rows = [{"query_id": f"q{i}", "context": ["s1", "s2"], "grades": [2, 0], "answer": a}
                for i, a in enumerate(answers)]
        (tmp_path / name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return tmp_path / name, [{**r, **validate(r["answer"], 2)} for r in rows]

    a, rows = write("a.jsonl", ["Vệ sinh lưới lọc [1]. Máy sẽ chạy lại.", "Kiểm tra ống xả [1].", "[NO_ANSWER]",
                                "[NO_ANSWER]\nThử lại sau [2]."])
    b, _ = write("b.jsonl", ["Vệ sinh lưới lọc [1]. Máy sẽ chạy lại [2].", "Không đủ thông tin.\n[NO_ANSWER]",
                             "Kiểm tra ống xả [2].", "[NO_ANSWER]"])
    counts = summary(rows)
    assert counts["abstained"] == ["q2", "q3"] and counts["abstained_with_other_text"] == ["q3"]
    assert counts["abstained_marker_first"] == ["q2", "q3"]
    assert counts["sentence_coverage"] == round(2 / 3, 4) and counts["answers_fully_cited"] == 1

    out = paired(a, b)
    assert out["queries"] == 4 and out["abstained"] == {"only_a": ["q2"], "only_b": ["q1"]}
    assert out["marker_first"] == {"only_a": ["q2"], "only_b": []}  # q1 of b has the marker after its reason
    # q0 is the only query both answered: coverage 0.5 -> 1.0, cited grades [2] -> [2, 0]
    assert out["coverage"] == {"n": 1, "a": 0.5, "b": 1.0, "diff": 0.5, "ci95": [0.5, 0.5]}
    assert out["grade_ge1"]["diff"] == -0.5 and out["grade2"] == {"n": 1, "a": 1.0, "b": 0.5, "diff": -0.5,
                                                                   "ci95": [-0.5, -0.5]}


def test_spread_counts_baseline_runs_and_marks_settings():
    row = lambda q, answer: {"query_id": q, "grades": [2, None], **validate(answer, 2)}
    fix = row("q3", "Vệ sinh lưới lọc [1].")
    runs = [[row("q1", "[NO_ANSWER]"), row("q2", "Vệ sinh lưới lọc [1]."), fix],
            [row("q1", "Không đủ.\n[NO_ANSWER]"), row("q2", "[NO_ANSWER]"), fix]]  # q1: the marker after a reason
    rows, line = spread(runs, {"(c)": [row("q1", "Vệ sinh lưới lọc [1]."), row("q3", "[NO_ANSWER]")]})
    assert rows == ["| q1 | 2 – | 2 | 1 |  |", "| q2 | 2 – | 1 | 1 |  |", "| q3 | 2 – | 0 | 0 | x |"]
    assert "anywhere per baseline run: 1, 2; at the start: 1, 1" in line and "anywhere: [1]; at the start: [2]" in line
