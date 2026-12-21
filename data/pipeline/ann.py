"""AMA-171: vector indexes compared, exact search (flat) against IVF and HNSW (faiss), over the e5 vectors.

`python -m pipeline.ann` (extra `course`: faiss-cpu) writes eval/results/ann-index/ (results.json, summary.md):
1. `kb`: the 1,349 chunk vectors of the KB index version and the 50 dev queries (sections by MaxP over the top 200
   chunks, dev qrels), as the dense branch of the system uses them.
2. `cranfield`: the 1,400 abstracts and 225 queries of pipeline.cranfield (top 100 documents, without each query's
   source document). `--cranfield-only` replaces this part in results.json and leaves the others as they are.
3. `scale`: synthetic collections of 10k, 100k and 1M vectors made from the real ones (each a KB or Cranfield
   vector plus Gaussian noise, renormalised), queried with the 275 real query vectors; no qrels, only agreement with
   exact search, speed, build time and size, which is where the indexes differ.

Indexes: flat (exact); IVF with nlist lists (nprobe swept); HNSW in two builds, M 16 / efConstruction 40 (faiss's
defaults) and M 32 / efConstruction 200 (a denser graph, slower to build), efSearch swept.

Measures: overlap@10 = share of the exact top 10 that the index returns in its top 10 (the usual "recall@10" of ANN
benchmarks); sim ratio@10 = the summed similarity of the returned top 10 over that of the exact top 10 (1.0 = as
close; a missed neighbour replaced by an almost equal one costs little); comparisons = vectors compared per query
(faiss counters); latency of one query on one thread (median and p95); the retrieval metrics of the course (MAP@100,
P/R/F1@10 and @100, nDCG@10) on real qrels. faiss does not raise efSearch to k: with efSearch < k, HNSW returns fewer
than k results, and an IVF that probes few lists may too; P@100 is over what is returned.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

from .common import DATA
from .evaluate import RESULTS, git_info, read_qrels
from .models import CACHE

OUT = RESULTS / "ann-index"
INDEX = "kb-2026-12-10-53593f"
K = 10
IVF_NPROBE = (1, 2, 4, 8, 16, 32, 64, 128)
HNSW_EF = (8, 16, 32, 64, 128, 256)
HNSW_BUILDS = {"hnsw16": (16, 40), "hnsw32": (32, 200)}  # M, efConstruction
SIZES = (10_000, 100_000, 1_000_000)
VECTORS = CACHE / "ann" / "vectors.npz"
DEV = DATA / "benchmark" / "retrieval"


def dev_queries() -> list[dict]:
    return [json.loads(line) for line in (DEV / "dev.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]


def encode() -> None:
    """The query and Cranfield vectors, in a process of their own: torch and faiss each bring an OpenMP runtime, and
    on macOS the second one aborts the process."""
    from . import cranfield as cf
    from .models import Embedder
    from .search import Index

    emb = Index(DATA / "indexes" / INDEX).manifest["embedding"]
    docs, qtexts, *_ = cf.load()
    cran_docs, cran_queries = cf.dense_vectors(docs, qtexts)
    kb_queries = Embedder(emb["model"], emb["revision"]).encode_queries([q["text"] for q in dev_queries()])
    VECTORS.parent.mkdir(parents=True, exist_ok=True)
    np.savez(VECTORS, kb_queries=kb_queries, cran_docs=cran_docs, cran_queries=cran_queries)


def vectors() -> dict[str, np.ndarray]:
    if not VECTORS.exists():
        subprocess.run([sys.executable, "-m", "pipeline.ann", "--encode"], check=True, cwd=DATA)
    from .search import Index

    v = {k: np.ascontiguousarray(a, dtype=np.float32) for k, a in np.load(VECTORS).items()}
    v["kb_docs"] = np.ascontiguousarray(Index(DATA / "indexes" / INDEX).vectors, dtype=np.float32)
    return v


def build(kind: str, vectors: np.ndarray, nlist: int = 32):
    import faiss

    d = vectors.shape[1]
    if kind == "flat":
        index = faiss.IndexFlatIP(d)
    elif kind == "ivf":
        index = faiss.IndexIVFFlat(faiss.IndexFlatIP(d), d, nlist, faiss.METRIC_INNER_PRODUCT)
        index.train(vectors)
    elif kind in HNSW_BUILDS:
        m, efc = HNSW_BUILDS[kind]
        index = faiss.IndexHNSWFlat(d, m, faiss.METRIC_INNER_PRODUCT)
        index.hnsw.efConstruction = efc
    else:
        raise ValueError(kind)
    index.add(vectors)
    return index


def settings(nlist: int) -> list[tuple[str, str, dict]]:
    """(label, kind, search parameter) of every configuration that is measured."""
    return ([("flat (exact)", "flat", {})]
            + [(f"IVF nlist {nlist}, nprobe {p}", "ivf", {"nprobe": p}) for p in IVF_NPROBE if p <= nlist]
            + [(f"HNSW M {m} efC {efc}, efSearch {e}", kind, {"efSearch": e})
               for kind, (m, efc) in HNSW_BUILDS.items() for e in HNSW_EF])


def configure(index, params: dict) -> None:
    if "nprobe" in params:
        index.nprobe = params["nprobe"]
    if "efSearch" in params:
        index.hnsw.efSearch = params["efSearch"]


def comparisons(kind: str) -> int:
    import faiss

    return int(faiss.cvar.indexIVF_stats.ndis if kind == "ivf" else faiss.cvar.hnsw_stats.ndis
               if kind in HNSW_BUILDS else 0)


def reset_stats() -> None:
    import faiss

    faiss.cvar.indexIVF_stats.reset()
    faiss.cvar.hnsw_stats.reset()


def timed(index, queries: np.ndarray, k: int = K, repeat: int = 3) -> tuple[float, float]:
    """Median and p95 of one query at a time on one thread, best of `repeat` per query, in ms."""
    import faiss

    threads = faiss.omp_get_max_threads()
    faiss.omp_set_num_threads(1)
    times = []
    for q in queries:
        best = min(_once(index, q[None, :], k) for _ in range(repeat))
        times.append(best * 1000)
    faiss.omp_set_num_threads(threads)  # builds use every core; 0 would mean one thread
    return float(np.median(times)), float(np.percentile(times, 95))


def _once(index, q: np.ndarray, k: int) -> float:
    t = time.perf_counter()
    index.search(q, k)
    return time.perf_counter() - t


def overlap(found: np.ndarray, exact: np.ndarray) -> float:
    return float(np.mean([len(set(f) & set(e)) / len(e) for f, e in zip(found, exact)]))


def sim_ratio(found_sims: np.ndarray, found_ids: np.ndarray, exact_sims: np.ndarray) -> float:
    """Summed similarity of what was found (a missing result counts 0) over the exact top k, averaged over queries."""
    got = np.where(found_ids >= 0, found_sims, 0.0).sum(axis=1)
    return float(np.mean(got / exact_sims.sum(axis=1)))


def sweep(vectors: np.ndarray, queries: np.ndarray, nlist: int, score=None, depth: int = 100) -> list[dict]:
    """Every setting on one collection: overlap@10 with exact search, comparisons, latency, and `score(ids)` (the
    retrieval metrics of the top `depth`) when qrels exist."""
    exact_sims, exact = build("flat", vectors).search(queries, K)
    built: dict[str, tuple] = {}
    rows = []
    for label, kind, params in settings(nlist):
        if kind not in built:
            t = time.perf_counter()
            index = build(kind, vectors, nlist)
            built[kind] = (index, time.perf_counter() - t)
        index, build_s = built[kind]
        configure(index, params)
        reset_stats()
        sims, top10 = index.search(queries, K)
        n_cmp = comparisons(kind) / len(queries) if kind != "flat" else float(len(vectors))
        median, p95 = timed(index, queries)
        row = {"setting": label, "kind": kind, **params, "overlap@10": round(overlap(top10, exact), 4),
               "sim_ratio@10": round(sim_ratio(sims, top10, exact_sims), 4),
               "comparisons": round(n_cmp, 1), "latency_ms_p50": round(median, 4), "latency_ms_p95": round(p95, 4),
               "build_s": round(build_s, 3), "bytes": size(index)}
        if score:
            row.update(score(index.search(queries, depth)[1]))
        rows.append(row)
    return rows


def size(index) -> int:
    import faiss

    return int(faiss.serialize_index(index).size)


# ---- the three collections ----------------------------------------------------------------------------------------
def kb(v: dict) -> dict:
    from .evaluate import query_metrics
    from .search import Index

    index = Index(DATA / "indexes" / INDEX)
    qs, qrels = dev_queries(), read_qrels(DEV / "qrels" / "dev.qrels")
    section = [c["section_id"] for c in index.chunks]

    def score(ids: np.ndarray) -> dict:
        per = []
        for q, row in zip(qs, ids):
            ranked = list(dict.fromkeys(section[i] for i in row if i >= 0))[:100]  # MaxP: first chunk wins
            per.append(query_metrics(ranked, qrels[q["query_id"]]))
        return mean(per)

    return {"collection": f"KB {INDEX}, chunks", "vectors": len(v["kb_docs"]), "queries": len(qs), "nlist": 32,
            "rows": sweep(v["kb_docs"], v["kb_queries"], 32, score, depth=200)}


def cranfield(v: dict) -> dict:
    from . import cranfield as cf
    from .evaluate import query_metrics

    docs, qtexts, qrels, sources = cf.load()
    ids, qids = list(docs), list(qtexts)

    def score(found: np.ndarray) -> dict:
        ranked = ([ids[i] for i in row if i >= 0 and ids[i] != sources.get(q)] for q, row in zip(qids, found))
        return mean([query_metrics(r[:cf.DEPTH], qrels[q]) for q, r in zip(qids, ranked)])

    return {"collection": "Cranfield abstracts", "vectors": len(v["cran_docs"]), "queries": len(qids), "nlist": 32,
            "rows": sweep(v["cran_docs"], v["cran_queries"], 32, score, depth=cf.DEPTH + 1)}


def scale(v: dict, sizes: tuple[int, ...] = SIZES, seed: int = 0) -> list[dict]:
    seeds = np.vstack([v["kb_docs"], v["cran_docs"]])
    queries = np.vstack([v["kb_queries"], v["cran_queries"]])
    rng = np.random.default_rng(seed)
    sigma = 0.5 / np.sqrt(seeds.shape[1])  # noise of norm ~0.5 around a unit vector: neighbours stay clustered
    out = []
    for n in sizes:
        vectors = seeds[rng.integers(0, len(seeds), n)] + rng.normal(0, sigma, (n, seeds.shape[1])).astype(np.float32)
        vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
        nlist = int(4 * np.sqrt(n))  # faiss guideline: 4..16 sqrt(n) lists
        out.append({"collection": f"synthetic {n:,}", "vectors": n, "queries": len(queries), "nlist": nlist,
                    "rows": sweep(vectors, queries, nlist)})
        print(f"scale {n:,} done", flush=True)
    return out


COURSE = ("map@100", "p@10", "recall@10", "f1@10", "p@100", "recall@100", "f1@100", "ndcg@10")


def mean(per: list[dict]) -> dict:
    return {m: round(float(np.mean([p[m] for p in per if p[m] is not None])), 4) for m in COURSE}


def markdown(parts: list[dict]) -> str:
    out = []
    for part in parts:
        rows = part["rows"]
        metrics = [m for m in COURSE if m in rows[0]]
        cols = ["setting", "overlap@10", "sim_ratio@10", "comparisons", "latency_ms_p50", "latency_ms_p95", "build_s", "bytes",
                *metrics]
        out.append(f"### {part['collection']}: {part['vectors']:,} vectors, {part['queries']} queries, "
                   f"IVF nlist {part['nlist']}\n\n| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n" + "".join(
                       "| " + " | ".join(str(r.get(c, "")) for c in cols) + " |\n" for r in rows))
    return "\n".join(out)


def run(out: Path = OUT, sizes: tuple[int, ...] = SIZES, cranfield_only: bool = False) -> None:
    v = vectors()
    if cranfield_only:
        saved = json.loads((out / "results.json").read_text(encoding="utf-8"))
        parts = [{**cranfield(v), "provenance": git_info()} if p["collection"] == "Cranfield abstracts" else p
                 for p in saved["parts"]]
        return write(out, saved["meta"], parts)
    parts = [kb(v), cranfield(v), *scale(v, sizes)]
    meta = {"faiss": __import__("faiss").__version__, "hnsw_builds": HNSW_BUILDS, "k": K,
            "threads_for_latency": 1, "provenance": git_info()}  # not "git": not a harness record
    write(out, meta, parts)


def write(out: Path, meta: dict, parts: list[dict]) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps({"meta": meta, "parts": parts}, indent=2) + "\n", encoding="utf-8")
    (out / "summary.md").write_text(markdown(parts), encoding="utf-8")
    print(markdown(parts))


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(prog="python -m pipeline.ann")
    p.add_argument("--sizes", type=int, nargs="*", default=list(SIZES))
    p.add_argument("--encode", action="store_true", help="only write the query and Cranfield vectors (no faiss)")
    p.add_argument("--cranfield-only", action="store_true", help="measure Cranfield again, keep the other parts")
    a = p.parse_args()
    encode() if a.encode else run(sizes=tuple(a.sizes), cranfield_only=a.cranfield_only)
