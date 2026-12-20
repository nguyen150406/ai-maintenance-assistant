from pipeline import jira

LINES = ["# r3: ndcg@10 on dev, baseline dense-e5-small", "", "note", "",
         "| System | Mean | Δ | 95% CI |", "|---|---|---|---|",
         "| dense-bge-m3 | 0.5000 | +0.1000 | [+0.0500, +0.1500] |",
         "| dense-qwen3-0.6b | 0.4000 | +0.0000 | [-0.0500, +0.0500] |"]


def test_wiki_tables_and_brackets():
    w = jira.wiki(LINES)
    assert w.startswith("h3. r3") and "||System||Mean||Δ||95% CI||" in w and "|---" not in w
    assert "| dense-bge-m3 | 0.5000 | +0.1000 | \\[+0.0500, +0.1500\\] |" in w


def test_rows_go_to_the_subtasks_that_name_them():
    calls = []

    def send(method, path, body=None):
        calls.append((method, path, body))
        if method == "GET":
            return {"issues": [{"key": "AMA-2", "fields": {"summary": "R3 · BAAI/bge-m3 (dense-bge-m3)"}},
                               {"key": "AMA-3", "fields": {"summary": "R3 · Qwen family (dense-qwen*)"}},
                               {"key": "AMA-4", "fields": {"summary": "R3 error analysis (M2)"}}]}
        return {}

    rows = dict(zip(["dense-bge-m3", "dense-qwen3-0.6b"], LINES[6:]))
    assert jira.post("AMA-1", LINES, rows, "r3", send) == ["AMA-1", "AMA-2", "AMA-3"]
    body = {path.split("/")[-2]: b["body"] for method, path, b in calls if method == "POST"}
    assert "dense-bge-m3" in body["AMA-1"] and "dense-qwen3-0.6b" in body["AMA-1"]
    assert "dense-bge-m3" in body["AMA-2"] and "qwen" not in body["AMA-2"]
    assert "dense-qwen3-0.6b" in body["AMA-3"] and "bge" not in body["AMA-3"]
    assert body["AMA-2"].endswith("eval/results/r3")
