"""AMA-170: the course's mandatory evaluation on Cranfield (1,400 aeronautics abstracts, 225 queries, Cleverdon's
relevance judgements), with the project's own retrievers.

- `python -m pipeline.cranfield fetch`: download the collection to data/raw/cranfield (git-ignored), checked by sha256.
- `python -m pipeline.cranfield run`: every system below, written to eval/results/cranfield/ (run files, results.json,
  summary.md). No LLM call; e5 encodes the 1,400 abstracts once (cached in eval/cache/embeddings).

Conventions:
- A document is its `.W` field (title and abstract; `.W` repeats the title). The qrels number the queries 1..225 in
  file order, not by their `.I` labels (001, 002, 004, ...), as ir_datasets does.
- Relevant = codes 1-4 (1 = complete answer ... 4 = minimum interest). Graded gain for nDCG = 5 - code. MAP, P, R and
  F1 count every relevant document alike.
- Each query was written from one paper, its source document. Cleverdon, Mills & Keen (1966, vol. 1, p. 33): "The
  'source' document for each question is removed from the collection when that question is being tested". We take the
  one `-1` line per query as that document (the qrels do not say so; see the card) and leave it out of every ranking
  before the cut at 100 and before the fusion. The other reading, `-1` as not relevant (ir_datasets), is reported as
  `source_kept`.
- Each system returns its top 100 ("the retrieved list"): MAP@100, P/R/F1@100 are over that list, P/R/F1@10 over the
  first 10. Significance: paired randomization test on per-query AP, bootstrap CI, Holm within one comparison table.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import tarfile
import urllib.request
from pathlib import Path

import numpy as np

from .analyze import analyzer
from .common import DATA
from .evaluate import RESULTS, bootstrap, git_info, holm, query_metrics, randomization
from .lexical import BM25, TfIdf

URL = "http://ir.dcs.gla.ac.uk/resources/test_collections/cran/cran.tar.gz"
SHA256 = "8c48a8412e4a7e6e0dd5af99c959f8d75fdf88135602adc1a56aa22770652d64"
RAW = DATA / "raw" / "cranfield"
OUT = RESULTS / "cranfield"
DEPTH = 100
E5 = ("intfloat/multilingual-e5-small", "614241f622f53c4eeff9890bdc4f31cfecc418b3")
METRICS = ("map@100", "p@10", "recall@10", "f1@10", "p@100", "recall@100", "f1@100", "ndcg@10", "mrr@10")
RECALL_LEVELS = [i / 10 for i in range(11)]


def fetch(folder: Path = RAW) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    tgz = folder / "cran.tar.gz"
    if not tgz.exists():
        urllib.request.urlretrieve(URL, tgz)
    if hashlib.sha256(tgz.read_bytes()).hexdigest() != SHA256:
        raise SystemExit(f"{tgz}: unexpected sha256, delete it and fetch again")
    with tarfile.open(tgz) as t:
        t.extractall(folder, filter="data")


def records(text: str) -> list[dict[str, str]]:
    """Split a SMART-format file into records: {"I": id, "T": ..., "W": ...}."""
    out = []
    for block in re.split(r"^\.I ", text, flags=re.MULTILINE)[1:]:
        head, *fields = re.split(r"^\.([TABW])\s*$", block, flags=re.MULTILINE)
        rec = {"I": head.strip()}
        rec.update({k: " ".join(v.split()) for k, v in zip(fields[::2], fields[1::2])})
        out.append(rec)
    return out


def load(folder: Path = RAW) -> tuple[dict[str, str], dict[str, str], dict[str, dict[str, int]], dict[str, str]]:
    """docs {doc id: text}, queries {"1".."225": text}, qrels {query: {doc: gain}}, sources {query: doc id}."""
    if not (folder / "cran.all.1400").exists():
        raise SystemExit("run `python -m pipeline.cranfield fetch` first")
    read = lambda name: (folder / name).read_text(encoding="latin-1")
    docs = {r["I"]: r.get("W") or r.get("T", "") for r in records(read("cran.all.1400"))}
    queries = {str(n): r["W"] for n, r in enumerate(records(read("cran.qry")), 1)}
    qrels: dict[str, dict[str, int]] = {}
    sources: dict[str, str] = {}
    for line in read("cranqrel").splitlines():
        if line.strip():
            q, d, code = line.split()
            if 1 <= int(code) <= 4:
                qrels.setdefault(q, {})[d] = 5 - int(code)
            elif code == "-1":
                sources[q] = d
    return docs, queries, qrels, sources


# ---- term choices (section 2 of the course): the project's word tokenizer, then stopwords, then a stemmer ----------
def make_analyzer(spec: str):
    """`words` = the project's `syllable` analyzer (lower-case \\w+, technical tokens kept whole), which on English
    text splits words; `+stop` drops scikit-learn's 318 English stopwords; `+stem` applies the Snowball English
    (Porter 2) stemmer."""
    from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

    base, *flags = spec.split("+")
    assert base == "words" and set(flags) <= {"stop", "stem"}, spec
    words = analyzer("syllable")
    stem = None
    if "stem" in flags:
        import Stemmer

        stem = Stemmer.Stemmer("english").stemWord

    def analyze(text: str) -> list[str]:
        terms = words(text)
        if "stop" in flags:
            terms = [t for t in terms if t not in ENGLISH_STOP_WORDS]
        return [stem(t) for t in terms] if stem else terms

    return analyze


# ---- metrics ------------------------------------------------------------------------------------------------------
def interpolated(ranked: list[str], rel: set[str]) -> list[float]:
    """11-point interpolated precision of one query over its retrieved list (the classic Cranfield curve)."""
    points, hits = [], 0
    for i, d in enumerate(ranked, 1):
        if d in rel:
            hits += 1
            points.append((hits / len(rel), hits / i))
    return [max((p for r, p in points if r >= level), default=0.0) for level in RECALL_LEVELS]


def score_run(run: dict[str, list[str]], qrels: dict[str, dict[str, int]]) -> dict:
    per_query = {q: query_metrics(run[q], rels) for q, rels in qrels.items()}
    curve = np.mean([interpolated(run[q], set(qrels[q])) for q in qrels], axis=0)
    return {"metrics": {m: round(float(np.mean([v[m] for v in per_query.values()])), 4) for m in METRICS},
            "pr11": [round(float(x), 4) for x in curve], "per_query": per_query}


def ranking(scores: np.ndarray, ids: list[str], skip: str | None = None, depth: int = DEPTH) -> list[str]:
    """The top `depth` documents, without `skip` (the query's source document)."""
    return [d for d in (ids[i] for i in np.argsort(-scores, kind="stable")[:depth + 1]) if d != skip][:depth]


def rrf(*runs: list[str], k: int = 60) -> list[str]:
    fused: dict[str, float] = {}
    for run in runs:
        for r, d in enumerate(run, 1):
            fused[d] = fused.get(d, 0.0) + 1 / (k + r)
    return [d for d, _ in sorted(fused.items(), key=lambda x: (-x[1], x[0]))][:DEPTH]


def compare(results: dict, pairs: list[tuple[str, str]], metric: str = "map@100") -> list[dict]:
    """Paired tests of `system` against `baseline` on a per-query metric; Holm across the pairs of one table."""
    rows = []
    for base, system in pairs:
        a, b = (results[s]["per_query"] for s in (base, system))
        d = np.array([b[q][metric] - a[q][metric] for q in sorted(a)])
        lo, hi = bootstrap(d)
        rows.append({"baseline": base, "system": system, "metric": metric, "delta": round(float(d.mean()), 4),
                     "ci": [round(lo, 4), round(hi, 4)], "p": round(randomization(d), 4),
                     "wtl": [int((d > 0).sum()), int((d == 0).sum()), int((d < 0).sum())]})
    for row, p in zip(rows, holm([r["p"] for r in rows])):
        row["p_holm"] = round(p, 4)
    return rows


def write_run(path: Path, tag: str, run: dict[str, list[str]], scores: dict[str, dict[str, float]] | None = None):
    lines = [f"{q} Q0 {d} {r} {(scores or {}).get(q, {}).get(d, -r):.6f} {tag}"
             for q in sorted(run, key=int) for r, d in enumerate(run[q], 1)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---- the experiment -----------------------------------------------------------------------------------------------
ANALYZERS = ("words", "words+stop", "words+stop+stem")


def dense_vectors(docs: dict[str, str], queries: dict[str, str]) -> tuple[np.ndarray, np.ndarray]:
    from .models import Embedder

    e = Embedder(*E5)
    return e.encode_passages(list(docs.values())), e.encode_queries(list(queries.values()))


def experiment(scores: dict[str, dict[str, np.ndarray]], ids: list[str], qrels: dict, skip: dict[str, str]) -> dict:
    """Runs, metrics and paired tests of every system, with the documents of `skip` ({query: doc}) out of its ranking."""
    runs = {s: {q: ranking(v, ids, skip.get(q)) for q, v in per.items()} for s, per in scores.items()}
    best_bm25 = max((s for s in runs if s.startswith("bm25-")),
                    key=lambda s: score_run(runs[s], qrels)["metrics"]["map@100"])
    hybrid = f"hybrid-{best_bm25}+e5"
    runs[hybrid] = {q: rrf(runs[best_bm25][q], runs["dense-e5-small"][q]) for q in qrels}
    results = {s: score_run(r, qrels) for s, r in runs.items()}
    tests = {
        "model (same terms)": compare(results, [(f"tfidf-{a}", f"bm25-{a}") for a in ANALYZERS]),
        "terms (BM25)": compare(results, [("bm25-words", f"bm25-{a}") for a in ANALYZERS[1:]]),
        "terms (TF-IDF)": compare(results, [("tfidf-words", f"tfidf-{a}") for a in ANALYZERS[1:]]),
        "dense and hybrid": compare(results, [(best_bm25, "dense-e5-small"), (best_bm25, hybrid)]),
    }
    return {"runs": runs, "results": results, "tests": tests, "best_bm25": best_bm25}


def table(e: dict) -> dict:
    """The part of an experiment that results.json keeps."""
    return {"systems": {s: {k: v for k, v in r.items() if k != "per_query"} for s, r in e["results"].items()},
            "tests": e["tests"], "best_bm25": e["best_bm25"]}


def run(out: Path = OUT) -> dict:
    provenance = git_info()  # before the run files below make the tree dirty
    docs, queries, qrels, sources = load()
    ids, chunks = list(docs), [{"text": t} for t in docs.values()]
    scores: dict[str, dict[str, np.ndarray]] = {}
    for spec in ANALYZERS:
        an = make_analyzer(spec)
        for name, model in (("tfidf", TfIdf(chunks, an)), ("bm25", BM25(chunks, an))):
            scores[f"{name}-{spec}"] = {q: model.scores(t) for q, t in queries.items()}
    doc_vecs, query_vecs = dense_vectors(docs, queries)
    scores["dense-e5-small"] = {q: doc_vecs @ v for q, v in zip(queries, query_vecs)}
    main, kept = experiment(scores, ids, qrels, sources), experiment(scores, ids, qrels, {})
    runs, results = main["runs"], main["results"]
    out.mkdir(parents=True, exist_ok=True)
    (out / "runs").mkdir(exist_ok=True)
    for s, r in runs.items():
        write_run(out / "runs" / f"{re.sub(r'[^A-Za-z0-9.+-]', '_', s)}.run", s, r)
    summary = {"collection": {"docs": len(docs), "queries": len(queries),
                              "relevant_pairs": sum(map(len, qrels.values())), "source_documents": len(set(sources.values())),
                              "sha256": SHA256},
               "depth": DEPTH, **table(main), "source_kept": table(kept),
               "provenance": provenance}  # not "git": these files are not harness records (pipeline check)
    (out / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    per_query = {s: {q: {m: (round(v, 4) if v is not None else None) for m, v in pq.items() if m in METRICS}
                     for q, pq in r["per_query"].items()} for s, r in results.items()}
    (out / "per_query.json").write_text(json.dumps(per_query, indent=1) + "\n", encoding="utf-8")
    (out / "summary.md").write_text(markdown(summary), encoding="utf-8")
    print(markdown(summary))
    return summary


def markdown(s: dict) -> str:
    c = s["collection"]
    return (f"Cranfield: {c['docs']} documents, {c['queries']} queries, {c['relevant_pairs']} relevant pairs; "
            f"top {s['depth']} per query.\n\n## Source document of each query removed (main results)\n\n"
            f"{tables(s, s['depth'])}\n## Source document kept and counted as not relevant\n\n"
            f"{tables(s['source_kept'], s['depth'])}")


def tables(s: dict, depth: int) -> str:
    head = "| System | " + " | ".join(METRICS) + " |\n|---|" + "---|" * len(METRICS) + "\n"
    rows = "".join(f"| `{n}` | " + " | ".join(f"{r['metrics'][m]:.4f}" for m in METRICS) + " |\n"
                   for n, r in s["systems"].items())
    pr = "| System | " + " | ".join(f"{x:.1f}" for x in RECALL_LEVELS) + " |\n|---|" + "---|" * 11 + "\n" + "".join(
        f"| `{n}` | " + " | ".join(f"{x:.3f}" for x in r["pr11"]) + " |\n" for n, r in s["systems"].items())
    tests = ""
    for title, rows_ in s["tests"].items():
        tests += f"\n**{title}**, {rows_[0]['metric']}\n\n| Baseline | System | Δ | 95% CI | p | p (Holm) | W/T/L |\n" \
                 "|---|---|---|---|---|---|---|\n" + "".join(
                     f"| `{r['baseline']}` | `{r['system']}` | {r['delta']:+.4f} | [{r['ci'][0]:+.4f}, {r['ci'][1]:+.4f}] "
                     f"| {r['p']:.4f} | {r['p_holm']:.4f} | {'/'.join(map(str, r['wtl']))} |\n" for r in rows_)
    return (f"{head}{rows}\n11-point interpolated precision (recall 0.0 to 1.0), "
            f"over the top {depth}:\n\n{pr}{tests}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(prog="python -m pipeline.cranfield")
    p.add_argument("command", choices=["fetch", "run"])
    a = p.parse_args()
    fetch() if a.command == "fetch" else run()
