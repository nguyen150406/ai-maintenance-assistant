import json

from pipeline import checks
from pipeline.common import sha256_file

HEAD = "query_id\tsection_id\tgrade\tannotator\tjudged_at\n"


def bench(tmp_path):
    root = tmp_path / "bench"
    (root / "pools").mkdir(parents=True)
    (root / "judgments").mkdir()
    pool = "# run bm25 kb-2026-12-10-53593f depth 10\nquery_id\tsection_id\truns\nq-1\ts:a\tbm25@1\nq-1\ts:b\tbm25@2\n"
    (root / "pools" / "dev.tsv").write_text(pool)
    (root / "pools" / "test.tsv").write_text(pool)
    return root


def test_clean_judgments_pass(tmp_path):
    root = bench(tmp_path)
    (root / "judgments" / "dev.M1.tsv").write_text(HEAD + "q-1\ts:a\t2\tM1\t-\nq-1\ts:b\t0\tM1\t-\n")
    (root / "judgments" / "dev.adj.tsv").write_text(HEAD + "q-1\ts:a\t1\tM3\t-\n")
    (root / "judgments" / "dev.claude.tsv").write_text(HEAD[:-1] + "\tnote\nq-1\ts:a\t2\tclaude\t-\treason\n")
    assert checks.judgments(root) == []


def test_each_judgment_error_is_caught(tmp_path):
    root = bench(tmp_path)
    (root / "judgments" / "dev.M2.tsv").write_text(
        HEAD + "q-1\ts:a\t3\tM2\t-\n" + "q-1\ts:x\t1\tM2\t-\n" + "q-1\ts:b\t1\tM3\t-\n" + "q-1\ts:b\t0\tM2\t-\n")
    (root / "judgments" / "test.claude.tsv").write_text(HEAD + "q-1\ts:a\t2\tclaude\t-\n")
    (root / "judgments" / "dev.bob.tsv").write_text(HEAD)
    (root / "judgments" / "dev.M3.tsv").write_text("query_id\tgrade\n")
    (root / "judgments" / "M1.tsv").write_text(HEAD)
    errors = "\n".join(checks.judgments(root))
    assert "M1.tsv: the file name must be <dev|test|breadth>.<annotator>.tsv" in errors
    assert "dev.M2.tsv:2: grade '3' is not 0, 1 or 2" in errors
    assert "dev.M2.tsv:3: q-1 s:x is not in pools/dev.tsv" in errors
    assert "dev.M2.tsv:4: annotator 'M3' does not match" in errors
    assert "dev.M2.tsv: q-1 s:b is judged 2 times" in errors
    assert "test.claude.tsv: LLM labels are not allowed on the test split" in errors
    assert "unknown annotator 'bob'" in errors
    assert "dev.M3.tsv: the header must start with" in errors


def test_result_checks(tmp_path):
    root = bench(tmp_path)
    (root / "qrels").mkdir()
    (root / "qrels" / "dev.qrels").write_text("q-1 0 s:a 2\n")
    versions = tmp_path / "versions.txt"
    versions.write_text("# frozen\nkb-2026-12-10-53593f  # the KB\n")
    exp = tmp_path / "results" / "e0"
    (exp / "runs" / "dev").mkdir(parents=True)
    (exp / "runs" / "dev" / "a-kb-2026-12-10-53593f.run").write_text("q-1 Q0 s:a 1 1.0 a\n")
    good = {"split": "dev", "git": {"dirty": False}, "index": {"version": "kb-2026-12-10-53593f"},
            "run_file": "runs/dev/a-kb-2026-12-10-53593f.run", "qrels_sha256": sha256_file(root / "qrels" / "dev.qrels")}
    (exp / "a.dev.json").write_text(json.dumps(good))
    assert checks.results(exp.parent, root, versions) == ([], [])
    (exp / "b.dev.json").write_text(json.dumps({**good, "git": {"dirty": True}, "index": {"version": "kb-x"},
                                                "run_file": "runs/dev/missing.run", "qrels_sha256": "old"}))
    (exp / "c.dev.json").write_text("{not json")
    errors, warnings = checks.results(exp.parent, root, versions)
    text = "\n".join(errors)
    assert "e0/b.dev.json: produced from uncommitted code" in text
    assert "index version 'kb-x' is not listed" in text
    assert "run file 'runs/dev/missing.run' is missing" in text
    assert "e0/c.dev.json: not valid JSON" in text
    assert warnings == ["results/e0/b.dev.json: scored on older dev qrels; rerun `pipeline eval` before comparing"]


def test_result_checks_skip_other_json_and_accept_windows_paths(tmp_path):
    root = bench(tmp_path)
    (root / "qrels").mkdir()
    (root / "qrels" / "dev.qrels").write_text("q-1 0 s:a 2\n")
    versions = tmp_path / "versions.txt"
    versions.write_text("kb-2026-12-10-53593f\n")
    exp = tmp_path / "results" / "e0"
    (exp / "runs" / "dev").mkdir(parents=True)
    (exp / "runs" / "dev" / "a-kb-2026-12-10-53593f.run").write_text("q-1 Q0 s:a 1 1.0 a\n")
    rec = {"split": "dev", "git": {"dirty": False}, "index": {"version": "kb-2026-12-10-53593f"},
           "run_file": "runs\\dev\\a-kb-2026-12-10-53593f.run", "qrels_sha256": sha256_file(root / "qrels" / "dev.qrels")}
    (exp / "a.dev.json").write_text(json.dumps(rec))
    (exp / "summary.json").write_text(json.dumps([1, 2]))
    (exp / "a.model.gen.dev.json").write_text(json.dumps({"counts": {}, "prompt": "vi"}))
    assert checks.results(exp.parent, root, versions) == ([], [])


def test_dirty_result_passes_only_when_verified_with_the_same_run_file(tmp_path):
    root = bench(tmp_path)
    (root / "qrels").mkdir()
    versions = tmp_path / "versions.txt"
    versions.write_text("kb-2026-12-10-53593f\n")
    exp = tmp_path / "results" / "e0"
    (exp / "runs" / "dev").mkdir(parents=True)
    run = exp / "runs" / "dev" / "a.run"
    run.write_text("q-1 Q0 s:a 1 1.0 a\n")
    rec = {"split": "dev", "git": {"dirty": True}, "index": {"version": "kb-2026-12-10-53593f"}, "run_file": "runs/dev/a.run"}
    (exp / "a.dev.json").write_text(json.dumps(rec))
    (exp / "oracle.dev.json").write_text(json.dumps({"tag": "oracle", "index": {}, "run_file": "runs/dev/a.run"}))
    listed = tmp_path / "verified.tsv"
    listed.write_text(f"result\trun_sha256\tverified_at\tmethod\nresults/e0/a.dev.json\t{sha256_file(run)}\tabc\trerun\n")
    assert checks.results(exp.parent, root, versions, listed) == ([], [])  # the hand-written oracle is skipped too
    run.write_text("q-1 Q0 s:b 1 1.0 a\n")  # the run changed after it was verified
    errors, _ = checks.results(exp.parent, root, versions, listed)
    assert errors == ["results/e0/a.dev.json: produced from uncommitted code (git.dirty); commit the code and rerun"]
    same = run.with_name("b.run")
    same.write_text("q-1 Q0 s:b 1 1.00004 b\n")
    assert checks.ranking_diff(run, same) == ""
    same.write_text("q-1 Q0 s:a 1 1.0 b\n")
    assert checks.ranking_diff(run, same).startswith("1 of 1 queries rank differently (1 in the top 10): q-1")
    run.write_text("q-1 Q0 s:a 1 2.0 a\nq-1 Q0 s:b 2 1.0 a\nq-1 Q0 s:c 3 0.5 a\n")
    same.write_text("q-1 Q0 s:b 1 2.0 b\nq-1 Q0 s:a 2 1.0 b\nq-1 Q0 s:c 3 0.5 b\n")  # a live LLM swapped its top 2
    assert checks.ranking_diff(run, same, head=2) == "" and checks.ranking_diff(run, same, head=1) != ""
