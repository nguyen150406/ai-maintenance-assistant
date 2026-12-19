from types import SimpleNamespace

from pipeline.passages import document_order, select, window


def fake_index():
    sections = {"a#2": {"document_id": "a", "order": 2, "heading_path": ["A", "two"], "text": "p1\np2\np3\np4"},
                "b#1": {"document_id": "b", "order": 1, "heading_path": ["B"], "text": "only"},
                "a#1": {"document_id": "a", "order": 1, "heading_path": ["A", "one"], "text": "first"}}
    parts = [("a#2", "p1"), ("a#2", "p2"), ("a#2", "p3"), ("a#2", "p4"), ("b#1", "only"), ("a#1", "first")]
    chunks = [{"section_id": s, "heading_path": sections[s]["heading_path"],
               "text": " > ".join(sections[s]["heading_path"]) + "\n" + p} for s, p in parts]
    return SimpleNamespace(sections=sections, sources={}, chunks=chunks,
                           scores=lambda query, mode: [float(query in c["text"]) for c in chunks])


def test_window_is_clipped_at_the_section_edges():
    assert window(4, 0, 1) == [0, 1]
    assert window(4, 3, 1) == [2, 3]
    assert window(4, 2, 1) == [1, 2, 3]
    assert window(1, 0, 1) == [0] and window(4, 2, 0) == [2]


def test_document_order_groups_by_document_then_position():
    assert document_order(fake_index(), ["b#1", "a#2", "a#1"]) == ["b#1", "a#1", "a#2"]
    assert document_order(fake_index(), ["a#2", "b#1", "a#1"]) == ["a#1", "a#2", "b#1"]


def test_select_keeps_the_matched_chunk_and_its_neighbours():
    index, sids = fake_index(), ["a#2", "b#1"]
    assert select(index, sids, "p4") == (sids, index)  # full, best first: the G1 context
    _, cut = select(index, sids, "p4", "chunks+neighbours")
    assert cut.sections["a#2"]["text"] == "p3\np4" and cut.sections["a#2"]["kept"] == ([2, 3], 4)
    assert cut.sections["b#1"]["text"] == "only"
    assert select(index, sids, "p1", "chunks")[1].sections["a#2"]["text"] == "p1"
    assert select(index, ["b#1", "a#2", "a#1"], "p1", order="document")[0] == ["b#1", "a#1", "a#2"]
