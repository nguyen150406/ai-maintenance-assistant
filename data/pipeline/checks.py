"""AMA-71: checks of the committed benchmark files, run in CI by `pipeline check`.

- Judgments (`data/benchmark/retrieval/judgments/<split>.<annotator>.tsv`): grades 0/1/2, every pair in the pool of
  its split, no pair twice in a file, the annotator column matches the file name, LLM labels on dev only.
- Results (`eval/results/<experiment>/<tag>.<split>.json`): produced from committed code, on a frozen index version
  listed in `eval/index-versions.txt`, with its run file present. Scored on older qrels than the current ones is a
  warning: rerun before comparing.

Errors fail the check (exit 1); warnings are printed and pass.
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

from . import benchmark
from .common import DATA, sha256_file

RESULTS = DATA.parent / "eval" / "results"
VERSIONS = DATA.parent / "eval" / "index-versions.txt"
MEMBERS = {"M1", "M2", "M3"}
COLUMNS = ["query_id", "section_id", "grade", "annotator", "judged_at"]


def judgments(root: Path = benchmark.BENCH) -> list[str]:
    errors = []
    for path in sorted((root / "judgments").glob("*.tsv")):
        where = path.relative_to(root)
        split, _, name = path.stem.partition(".")
        if split not in ("dev", "test"):
            errors.append(f"{where}: the file name must be <dev|test>.<annotator>.tsv")
            continue
        if name not in MEMBERS | benchmark.PRELABELS | {"adj"}:
            errors.append(f"{where}: unknown annotator {name!r} in the file name (M1, M2, M3, adj or claude)")
            continue
        if name in benchmark.PRELABELS and split != "dev":
            errors.append(f"{where}: LLM labels are allowed on the dev split only")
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


def results(folder: Path = RESULTS, root: Path = benchmark.BENCH, versions: Path = VERSIONS) -> tuple[list, list]:
    errors, warnings = [], []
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
        if (r.get("git") or {}).get("dirty") is not False:
            errors.append(f"{where}: produced from uncommitted code (git.dirty); commit the code and rerun")
        if (version := (r.get("index") or {}).get("version")) not in known:
            errors.append(f"{where}: index version {version!r} is not listed in eval/index-versions.txt")
        if not r.get("run_file") or not (path.parent / str(r["run_file"]).replace("\\", "/")).is_file():  # Windows
            errors.append(f"{where}: run file {r.get('run_file')!r} is missing")
        if r.get("qrels_sha256") and r["qrels_sha256"] != qrels.get(r.get("split")):
            warnings.append(f"{where}: scored on older {r.get('split')} qrels; rerun `pipeline eval` before comparing")
    return errors, warnings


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
