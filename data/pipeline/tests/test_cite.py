from pipeline.cite import citation_grade, validate


def test_validate_valid_invalid_uncited_abstention():
    ok = validate("Lưới lọc bơm xả bị tắc [1]. Làm theo các bước sau:\n1. Ngắt điện. [2]\n2. Vặn nắp lọc ra [1][2].\n"
                  "Lưu ý an toàn: gọi kỹ thuật viên nếu phải tháo bo mạch.", 3)
    assert ok["ok"] and ok["cited"] == [1, 2] and ok["sentences"] == 3 and ok["coverage"] == 1.0

    bad = validate("Kiểm tra ống xả [7]. Vệ sinh lưới lọc [1]. Máy sẽ tự chạy lại.", 3)
    assert bad["invalid"] == [7] and bad["cited"] == [1] and not bad["ok"]
    assert bad["uncited"] == ["Kiểm tra ống xả [7].", "Máy sẽ tự chạy lại."] and bad["coverage"] == round(1 / 3, 4)

    none = validate("[NO_ANSWER]\nTài liệu không nói về hãng này.", 3)
    assert none["abstained"] and none["ok"] and none["cited"] == [] and none["coverage"] is None


def test_citation_grade_counts_cited_sections_only():
    rows = [{"grades": [2, 0, None], "cited": [1, 2, 3]}, {"grades": [1, 2], "cited": [1]}]
    assert citation_grade(rows) == {"citations": 4, "grade_ge1": 0.5, "grade2": 0.25, "unjudged": 1}
