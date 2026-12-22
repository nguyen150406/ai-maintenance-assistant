"""KB2 regression: the current best system on the old and on the new index, on the 50 dev queries.

The frozen dev qrels only know the 132 old documents, so they stay untouched. Here the top 10 of both runs is
labelled (pipeline.label, Claude Haiku 5.5) and saved next to this file: labels.dev.tsv. Two views:
  same labeller: every section of both runs graded by Haiku;
  dev labels:    the frozen label where there is one, Haiku only for the new sections.
Run from data/:  python ../eval/results/kb2-more-appliances/compare_kb.py
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, ".")
from pipeline import evaluate as ev  # noqa: E402
from pipeline.benchmark import queries, read_run  # noqa: E402
from pipeline.common import INDEXES  # noqa: E402
from pipeline.label import label, write  # noqa: E402
from pipeline.search import Index  # noqa: E402

HERE = Path(__file__).parent
OLD, NEW = "kb-2026-12-10-53593f", "kb-2026-12-22-a23a3a"
runs = {k: read_run(HERE / "runs" / "dev" / f"kb2-{k}-{v}.run")[2] for k, v in (("old", OLD), ("new", NEW))}
qs = {q["query_id"]: q for q in queries("dev")}
path = HERE / "labels.dev.tsv"


def read() -> dict:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {(r["query_id"], r["section_id"]): int(r["grade"]) for r in csv.DictReader(f, delimiter="\t")}


pairs = {(q, s) for run in runs.values() for q, sids in run.items() for s in sids}
if todo := sorted(pairs - set(read())):
    write(path, label(todo, qs, Index(INDEXES / NEW)))
haiku = read()
frozen = {(q, s): g for q, rel in ev.read_qrels(Path("benchmark/retrieval/qrels/dev.qrels")).items() for s, g in rel.items()}
out = {}
for view, grades in (("same labeller", {k: haiku[k] for k in pairs}), ("dev labels", {**haiku, **frozen})):
    rels = {q: {s: g for (p, s), g in grades.items() if p == q} for q in qs}
    rows = {k: {q: ev.query_metrics(run[q], rels[q]) for q in qs} for k, run in runs.items()}
    both = [q for q in qs if rows["old"][q]["ndcg@10"] is not None]
    d = np.array([rows["new"][q]["ndcg@10"] - rows["old"][q]["ndcg@10"] for q in both])
    first = {k: sum(any(rels[q].get(s) == 2 for s in run[q][:3]) for q in qs) for k, run in runs.items()}
    out[view] = {"queries": len(both), **{f"ndcg@10 {k}": round(float(np.mean([rows[k][q]["ndcg@10"] for q in both])), 4) for k in runs},
                 **{f"p@5 {k}": round(float(np.mean([rows[k][q]["p@5"] for q in both])), 3) for k in runs},
                 **{f"a grade-2 section in the top 3, {k}": f"{n} of {len(qs)}" for k, n in first.items()},
                 "difference": round(float(d.mean()), 4), "ci95": [round(x, 4) for x in ev.bootstrap(d)], "p": round(ev.randomization(d), 4),
                 "lower by more than 0.2": [q for q, x in zip(both, d) if x < -0.2], "higher by more than 0.2": [q for q, x in zip(both, d) if x > 0.2]}
(HERE / "compare_kb.dev.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=1))
