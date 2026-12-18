import pytest

from pipeline.chunk import STRATEGIES, chunk_section, table_rows_parts

META = {"section_id": "src:x#s0001", "heading_path": ["Máy giặt", "Bảng mã lỗi"]}
ROWS = ["| Mã | Nguyên nhân | Cách xử lý |"] + [
    f"| {c} | Lỗi cấp nước số {i} do van nước đóng hoặc lưới lọc bị nghẹt | Mở van, vệ sinh lưới lọc rồi chạy lại |"
    for i, c in enumerate(["4C", "4E", "5C", "5E", "UE", "dC", "HE", "LE"])
]
TEXT = "Giới thiệu về các mã lỗi thường gặp.\n" + "\n".join(ROWS) + "\nLiên hệ trung tâm bảo hành nếu lỗi vẫn còn."


def test_error_code_rows_stay_whole_with_header():
    chunks = chunk_section(META, TEXT, "table_rows")
    for row in ROWS[1:]:
        holders = [c for c in chunks if row in c["text"]]
        assert len(holders) == 1 and ROWS[0] in holders[0]["text"]  # one chunk per row, with the header
    assert all(c["text"].startswith("Máy giặt > Bảng mã lỗi\n") for c in chunks)


def test_fixed_windows_can_cut_rows_but_cover_all_words():
    chunks = chunk_section(META, TEXT, "fixed", max_words=30, overlap_words=5)
    assert len(chunks) > 1
    assert any(not any(r in c["text"] for c in chunks) for r in ROWS[1:])  # the naive baseline splits rows
    words = set(" ".join(c["text"] for c in chunks).split())
    assert set(TEXT.split()) <= words


@pytest.mark.parametrize("strategy", sorted(STRATEGIES))
def test_ids_and_section_link(strategy):
    chunks = chunk_section(META, TEXT, strategy, max_words=30, overlap_words=5, max_chars=100)
    assert [c["chunk_id"] for c in chunks] == [f"src:x#s0001@{strategy}-{n:03d}" for n in range(1, len(chunks) + 1)]
    assert all(c["chunk_id"].split("@")[0] == c["section_id"] == "src:x#s0001" for c in chunks)


def test_unknown_strategy():
    with pytest.raises(ValueError):
        chunk_section(META, TEXT, "semantic")


def test_table_rows_keeps_lead_ins_with_their_list_and_splits_long_lines():
    text = "\n".join(["a" * 50, "Làm theo các bước sau:", "- bước 1", "Dưới đây là bảng mã lỗi:", "| Mã | Ý nghĩa |",
                      "| E1 | Lỗi |", "Câu một dài. " * 10 + "Câu cuối."])
    parts = table_rows_parts(text, max_chars=70)
    assert parts[0] == "a" * 50 and parts[1] == "Làm theo các bước sau:\n- bước 1"  # lead-in moved to its list
    assert "| Mã | Ý nghĩa |\n| E1 | Lỗi |" in parts and not any(p.startswith("Dưới đây") for p in parts)
    assert all(len(p) <= 70 for p in parts[3:]) and parts[-1].endswith("Câu cuối.")


def test_table_rows_balances_parts_instead_of_leaving_a_short_tail():
    text = "\n".join(["x" * 40] * 7)  # 287 chars: greedy packing at 250 would leave a 41-char tail
    parts = table_rows_parts(text, max_chars=250)
    assert len(parts) == 2 and min(map(len, parts)) >= 100


def test_prefix_options():
    heading = " > ".join(META["heading_path"])
    assert chunk_section(META, TEXT, "section")[0]["text"] == f"{heading}\n{TEXT}"
    assert chunk_section(META, TEXT, "section", prefix="none")[0]["text"] == TEXT
    assert chunk_section(META, TEXT, "section", prefix="meta", tags="Máy giặt / Washing machine · Samsung")[0][
        "text"] == f"Máy giặt / Washing machine · Samsung\n{heading}\n{TEXT}"
    with pytest.raises(ValueError):
        chunk_section(META, TEXT, "section", prefix="title")
