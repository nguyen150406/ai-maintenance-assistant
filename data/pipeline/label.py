"""Draft relevance labels for pooled (query, section) pairs from Claude Haiku 5.5, with the grading rules of
data/benchmark/retrieval/README.md. Never for the test split; a member's grade always wins (`pipeline qrels`).

Run from data/:  python -m pipeline.label --split breadth --version kb-...      label the unjudged pairs of the pool
                 python -m pipeline.label --check RUN_FILE --version kb-...     label the top 10 of a dev run that is
                                                                               already judged and report the agreement
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .benchmark import BENCH, queries, read_judgments, read_pool, read_run
from .common import INDEXES
from .llm import LLM
from .search import Index

MODEL, BATCH, LIMIT = "claude-haiku-5-5", 10, 2500  # sections per call, characters of a section shown
# read by pattern, not json.loads: a reason may hold unescaped quotes
ITEM = re.compile(r'"n":\s*(\d+),\s*"grade":\s*([012]),\s*"why":\s*"(.*?)"\s*\}', re.DOTALL)
PROMPT = """You label search results for a home appliance assistant used in Vietnam. For the user's question, grade every numbered section of the knowledge base.

Grades:
2 = answers the question for the stated device and brand. For a symptom: causes and fixes for this symptom on this device, from that brand or from a source that applies to all brands. For an error code: the meaning and the action of that code for that brand. For a how-to: the procedure.
1 = the same device and the same or a close problem, but only part of the answer (causes without fixes, one narrow step, the meaning of a code without what to do); or another brand's page whose advice is generic.
0 = not useful: another device or another problem, another brand's meaning of the same code (codes differ across brands), navigation or marketing text, a bare introduction.
Judge what the section itself says, not what its document may say elsewhere. Be strict: an introduction that only names the problem is 0.

Question: {text}
Facts: {facts}

{sections}

Reply with one JSON array and nothing else, one item per section in order: [{{"n": 1, "grade": 0, "why": "at most 15 words"}}, ...]"""


def label(pairs: list[tuple[str, str]], qs: dict[str, dict], index: Index, workers: int = 12) -> dict[tuple, tuple]:
    """{(query_id, section_id): (grade, why)}. A reply that does not grade every section is asked again."""
    llm = LLM(MODEL, effort="low")
    by_query = defaultdict(list)
    for qid, sid in pairs:
        by_query[qid].append(sid)
    batches = [(q, sids[i:i + BATCH]) for q, sids in by_query.items() for i in range(0, len(sids), BATCH)]

    def one(batch):
        qid, sids = batch
        q, blocks = qs[qid], []
        for n, sid in enumerate(sids, 1):
            sec = index.sections[sid]
            src = index.sources[sec["document_id"]]
            brand = ", ".join(sec.get("brand_ids") or []) or "all brands"
            device = ", ".join(sec.get("category_ids") or [])
            blocks.append(f"[{n}] {' > '.join(sec['heading_path'])} ({src['publisher']}; device: {device}; brand: {brand})\n"
                          f"{sec['text'][:LIMIT]}")
        facts = {k: q[k] for k in ("category_id", "brand_id", "model_id", "error_code", "hidden_facts") if k in q}
        prompt = PROMPT.format(text=q["text"], facts=json.dumps(facts, ensure_ascii=False), sections="\n\n".join(blocks))
        for again in ("", "\n\nGrade every section, one item each."):  # another text: replies are cached per request
            raw = llm.chat([{"role": "user", "content": prompt + again}], max_tokens=6000)["content"]
            rows = {int(n): (int(g), why) for n, g, why in ITEM.findall(raw)}
            if set(rows) == set(range(1, len(sids) + 1)):
                return {(qid, sid): rows[n] for n, sid in enumerate(sids, 1)}
        if len(sids) == 1:
            raise SystemExit(f"{qid} {sids[0]}: no usable label: {raw[:200]}")
        return {k: v for sid in sids for k, v in one((qid, [sid])).items()}  # it skipped a section: ask one by one

    out: dict[tuple, tuple] = {}
    with ThreadPoolExecutor(workers) as pool:
        for part in pool.map(one, batches):
            out |= part
    return out


def write(path: Path, labels: dict[tuple, tuple]) -> None:
    """Adds rows to a judgments file; existing rows stay as they are."""
    rows = []
    if path.exists():
        with path.open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
    today = dt.date.today().isoformat()
    rows += [{"query_id": q, "section_id": s, "grade": g, "annotator": "claude", "judged_at": today,
              "note": " ".join(why.split())} for (q, s), (g, why) in labels.items()]
    rows.sort(key=lambda r: (r["query_id"], r["section_id"]))
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ["query_id", "section_id", "grade", "annotator", "judged_at", "note"], delimiter="\t",
                           lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--split", default="breadth", choices=["dev", "breadth"])
    p.add_argument("--version", required=True)
    p.add_argument("--check", type=Path)
    a = p.parse_args()
    index = Index(INDEXES / a.version)
    if a.check:
        from .benchmark import kappas
        known = read_judgments("dev")["claude"]
        qs = {q["query_id"]: q for q in queries("dev")}
        pairs = [(q, s) for q, sids in read_run(a.check)[2].items() for s in sids if (q, s) in known]
        new = {k: g for k, (g, _) in label(pairs, qs, index).items()}
        table = [[sum(known[k] == i and new[k] == j for k in new) for j in range(3)] for i in range(3)]
        print(f"{len(new)} pairs; rows = existing label 0/1/2, columns = Haiku 0/1/2: {table}")
        print(kappas({"claude": {k: known[k] for k in new}, "haiku": new}))
        return
    qs = {q["query_id"]: q for q in queries(a.split)}
    done = read_judgments(a.split).get("claude", {})
    pairs = [k for k in read_pool(BENCH / "pools" / f"{a.split}.tsv")[1] if k not in done]
    write(BENCH / "judgments" / f"{a.split}.claude.tsv", label(pairs, qs, index))
    print(f"{len(pairs)} pairs labelled")


if __name__ == "__main__":
    main()
