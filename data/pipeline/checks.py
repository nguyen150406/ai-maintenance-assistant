"""AMA-71: checks of the committed benchmark files, run in CI by `pipeline check`.

- Judgments (`data/benchmark/retrieval/judgments/<split>.<annotator>.tsv`): grades 0/1/2, every pair in the pool of
  its split, no pair twice in a file, the annotator column matches the file name, LLM labels on dev only.
- Results (`eval/results/<experiment>/<tag>.<split>.json`): produced from committed code, on a frozen index version
  listed in `eval/index-versions.txt`, with its run file present. Scored on older qrels than the current ones is a
  warning: rerun before comparing. A result written from uncommitted code passes only when `check --verify` reran it
  from a commit on a clean tree, got the same run, and listed it in `eval/results/verified.tsv` with the sha256 of its
  run file; a changed run file fails again.

Errors fail the check (exit 1); warnings are printed and pass.
"""
from __future__ import annotations

import csv
import json
import tempfile
from collections import Counter
from pathlib import Path

from . import benchmark
from .common import DATA, sha256_file

RESULTS = DATA.parent / "eval" / "results"
VERSIONS = DATA.parent / "eval" / "index-versions.txt"
VERIFIED = RESULTS / "verified.tsv"
VERIFIED_COLUMNS = ["result", "run_sha256", "verified_at", "method"]
MEMBERS = {"M1", "M2", "M3"}
COLUMNS = ["query_id", "section_id", "grade", "annotator", "judged_at"]


def judgments(root: Path = benchmark.BENCH) -> list[str]:
    errors = []
    for path in sorted((root / "judgments").glob("*.tsv")):
        where = path.relative_to(root)
        split, _, name = path.stem.partition(".")
        if split not in ("dev", "test", "breadth"):
            errors.append(f"{where}: the file name must be <dev|test|breadth>.<annotator>.tsv")
            continue
        if name not in MEMBERS | benchmark.PRELABELS | {"adj"}:
            errors.append(f"{where}: unknown annotator {name!r} in the file name (M1, M2, M3, adj or claude)")
            continue
        if name in benchmark.PRELABELS and split == "test":
            errors.append(f"{where}: LLM labels are not allowed on the test split")
            continue
        _, pool = benchmark.read_pool(root / "pools" / f"{split}.tsv")
        with path.open(encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f, delimiter="\t")
            if (reader.fieldnames or [])[:5] != COLUMNS:
                errors.append(f"{where}: the header must start with {' '.join(COLUMNS)}")
                continue
            rows = list(reader)
        allowed = MEMBERS if name == "adj" else {name}  # the adjudication file records who adjudicated
        for n, r in enumerate(rows, 2):
            if r["grade"] not in {"0", "1", "2"}:
                errors.append(f"{where}:{n}: grade {r['grade']!r} is not 0, 1 or 2")
            if (r["query_id"], r["section_id"]) not in pool:
                errors.append(f"{where}:{n}: {r['query_id']} {r['section_id']} is not in pools/{split}.tsv")
            if r["annotator"] not in allowed:
                errors.append(f"{where}:{n}: annotator {r['annotator']!r} does not match the file name")
        counts = Counter((r["query_id"], r["section_id"]) for r in rows)
        errors += [f"{where}: {q} {s} is judged {c} times" for (q, s), c in counts.items() if c > 1]
    return errors


def verified(path: Path = VERIFIED) -> dict[str, str]:
    """result path as `results/<experiment>/<file>.json` -> sha256 of the run file that `check --verify` reproduced."""
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {r["result"]: r["run_sha256"] for r in csv.DictReader(f, delimiter="\t")}


def results(folder: Path = RESULTS, root: Path = benchmark.BENCH, versions: Path = VERSIONS,
            listed: Path = VERIFIED) -> tuple[list, list]:
    errors, warnings = [], []
    reproduced = verified(listed)
    known = {line.split("#")[0].strip() for line in versions.read_text(encoding="utf-8").splitlines()} - {""}
    qrels = {p.stem: sha256_file(p) for p in (root / "qrels").glob("*.qrels")}
    for path in sorted(folder.glob("*/*.json")):
        where = path.relative_to(folder.parent)
        try:
            r = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as e:
            errors.append(f"{where}: not valid JSON ({e})")
            continue
        if not isinstance(r, dict) or not {"run_file", "per_query", "config"} & r.keys():
            continue  # not a run record: answers (`.gen.`), OCR summaries and other tables are not checked here
        if "metrics" not in r and "git" not in r:
            continue  # written by hand, not by code (the G1 oracle run from the qrels): nothing to reproduce
        run = path.parent / str(r.get("run_file")).replace("\\", "/")  # Windows
        if (r.get("git") or {}).get("dirty") is not False and \
                reproduced.get(where.as_posix(), "-") != (sha256_file(run) if run.is_file() else None):
            errors.append(f"{where}: produced from uncommitted code (git.dirty); commit the code and rerun")
        if (version := (r.get("index") or {}).get("version")) not in known:
            errors.append(f"{where}: index version {version!r} is not listed in eval/index-versions.txt")
        if not r.get("run_file") or not run.is_file():
            errors.append(f"{where}: run file {r.get('run_file')!r} is missing")
        if r.get("qrels_sha256") and r["qrels_sha256"] != qrels.get(r.get("split")):
            warnings.append(f"{where}: scored on older {r.get('split')} qrels; rerun `pipeline eval` before comparing")
    return errors, warnings


def ranking_diff(old: Path, new: Path, scores: bool = True, tol: float = 1e-4, head: int = 0,
                 skip: frozenset = frozenset()) -> str:
    """'' when both TREC runs rank the same sections at the same ranks (and, with `scores`, scores within `tol`);
    else which queries differ. Latency records with a live LLM stage: `head` = the top N that the LLM ordered,
    compared as a set; `skip` = queries a live CRAG rewrite changed, not compared."""
    def read(p: Path) -> dict:
        out: dict[str, list] = {}
        for line in p.read_text(encoding="utf-8").splitlines():  # write_run writes each query's lines in rank order
            qid, _, sid, _, score, _ = line.split()
            out.setdefault(qid, []).append((sid, float(score)))
        return out

    a, b = read(old), read(new)
    ids = {q: ([s for s, _ in a.get(q, [])], [s for s, _ in b.get(q, [])]) for q in (a.keys() | b.keys()) - skip}
    changed = sorted(q for q, (x, y) in ids.items() if sorted(x[:head]) != sorted(y[:head]) or x[head:] != y[head:])
    if changed:
        top = sum(ids[q][0][:10] != ids[q][1][:10] for q in changed)
        return f"{len(changed)} of {len(ids)} queries rank differently ({top} in the top 10): {' '.join(changed)}"
    drift = max((abs(x[1] - y[1]) for q in a for x, y in zip(a[q], b[q])), default=0.0)
    return f"same ranking, max score difference {drift:.6f} > {tol}" if scores and drift > tol else ""


def verify(paths: list[Path], listed: Path = VERIFIED, folder: Path = RESULTS) -> int:
    """Rerun each result's recorded config from the committed code on a clean tree (split, variant and index version
    of the record; cached reranker and LLM scores) and list it in `listed` when its run file comes out the same.
    Latency records were timed with the caches off: only their rankings are compared. When such a record has a
    Claude stage, its live answers were never cached, so a rerun cannot give its order back: a last-stage Claude
    reranker is checked on the set of its top N (the candidates it got) and the ranks below; CRAG on the same gate
    decisions and first-pass top scores, and the ranking of the queries it did not rewrite. LLM calls are read from
    the cache only: a call that is not cached fails that rerun, it is never sent (no API key is read)."""
    from . import evaluate, llm

    llm.api_key = lambda *_, **__: None
    git = evaluate.git_info()
    if git["dirty"] is not False:
        raise SystemExit("commit first: verification reruns the committed code on a clean tree")
    failed = 0
    for path in paths:
        path = Path(path).resolve()
        where = path.relative_to(folder.parent.resolve()).as_posix()
        r = json.loads(path.read_text(encoding="utf-8"))
        run = path.parent / r["run_file"]
        with tempfile.TemporaryDirectory() as tmp:
            system = Path(tmp) / f"{r['config']['name']}.yaml"
            system.write_text(json.dumps(r["config"], ensure_ascii=False), encoding="utf-8")  # JSON is YAML
            measured = (r.get("latency_ms") or {}).get("mode") == "measured"
            cfg, method = r["config"], ("rerun, same ranking" if measured else "rerun, same ranking and scores (1e-4)")
            stages = [cfg[k] for k in ("rerank", "rerank2", "rerank3") if cfg.get(k)]
            head = stages[-1].get("top_n", 20) if measured and stages and stages[-1]["model"].startswith("claude-") else 0
            rounds = (r.get("crag") or {}).get("rounds", {}) if measured and cfg.get("crag") else {}
            parts = [f"same top-{head} candidates and ranks below"] if head else []
            if rounds:
                parts.append(f"same gate decisions, same ranking of the {len(r['per_query']) - len(rounds)} queries "
                             "not rewritten")
            if parts:
                method = f"rerun, {', '.join(parts)}; live LLM order not reproducible (latency record)"
            try:
                rec = evaluate.evaluate([system], r["split"], r["variant"], "verify", r["index"]["version"],
                                        results=Path(tmp))[0]
                diff = ranking_diff(run, Path(tmp) / "verify" / rec["run_file"], not measured, head=head,
                                    skip=frozenset(rounds))
                gate = {q: v[0]["top_score"] for q, v in ((rec.get("crag") or {}).get("rounds") or {}).items()}
                if rounds and (gate.keys() != rounds.keys()
                               or any(abs(gate[q] - rounds[q][0]["top_score"]) > 1e-3 for q in gate)):
                    diff = f"CRAG rewrites other queries or sees other first-pass top scores; {diff}"
            except SystemExit as e:  # an uncached LLM call ends here
                diff = f"rerun failed: {e}"
        if diff:
            print(f"::error::{where}: does not reproduce at {git['commit'][:12]}: {diff}")
            failed += 1
            continue
        new = not listed.exists()
        with listed.open("a", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter="\t", lineterminator="\n")
            if new:
                w.writerow(VERIFIED_COLUMNS)
            w.writerow([where, sha256_file(run), git["commit"], method])
        print(f"{where}: reproduced at {git['commit'][:12]}, listed in {listed.name}")
    return 1 if failed else 0


def run() -> int:
    errors = judgments()
    more, warnings = results()
    errors += more
    for w in warnings:
        print(f"::warning::{w}")
    for e in errors:
        print(f"::error::{e}")
    print(f"benchmark checks: {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0
