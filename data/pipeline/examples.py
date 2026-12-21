"""AMA-172: worked examples for the course report, computed on the project's own data (the course asks that every
example of sections 2-4 come from it). `python -m pipeline.examples` writes eval/cache/course/examples.md: it quotes
KB text, so it stays out of git like the other files that repeat the KB.

1. Term choices: one dev query under each analyzer.
2. Inverted index: df, idf and the first postings of the query terms, as bm25s stores them.
3. Ranking formulas: the BM25 and the TF-IDF cosine score of the same chunk, term by term, recomputed by hand and
   checked against the libraries.
4. Dense: a cross-language query, top 5 of BM25 and of e5.
5. IVF: k-means lists of the KB vectors, by device category, and the lists a query probes.
6. HNSW idea: a greedy walk on a one-layer neighbour graph, then with a sparse upper layer.
"""
from __future__ import annotations

import collections
import json
import math

import numpy as np

from .analyze import analyzer
from .common import DATA
from .lexical import BM25, TfIdf
from .models import CACHE, Embedder
from .search import Index

INDEX = DATA / "indexes" / "kb-2026-12-10-53593f"
OUT = CACHE / "course" / "examples.md"
SPECS = ("v1", "syllable", "syllable+fold", "syllable+stop", "word", "word+fold")
QUERY = "Máy giặt LG báo lỗi F-07, không vắt được"
LEXICAL_QUERY = "máy giặt không vắt được"
XL_QUERY = "q-dev-013"
K1, B = 1.5, 0.75


def main() -> None:
    index = Index(INDEX)
    chunks = index.chunks
    heading = {s: " > ".join(v["heading_path"]) for s, v in index.sections.items()}
    name = lambda i: f"`{chunks[i]['chunk_id']}` ({heading.get(chunks[i]['section_id'], '')[:70]})"  # noqa: E731
    md = ["# Worked examples from the project's data\n"]

    md.append(f"## 1. Term choices\n\nQuery: \"{QUERY}\"\n\n| Analyzer | Terms |\n|---|---|")
    md += [f"| `{s}` | {' · '.join(analyzer(s)(QUERY))} |" for s in SPECS]

    spec = "syllable+fold"
    an = analyzer(spec)
    docs = [an(c["text"]) for c in chunks]
    n, avgdl = len(docs), float(np.mean([len(d) for d in docs]))
    terms = an(LEXICAL_QUERY)
    df = {t: sum(t in set(d) for d in docs) for t in terms}
    idf = {t: math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5)) for t in terms}
    bm25 = BM25(chunks, spec, K1, B)
    stored = bm25.model.scores
    md.append(f"\n## 2. Inverted index ({spec}, k1 {K1}, b {B})\n\n{n} chunks, {len(bm25.vocab)} terms, "
              f"{len(stored['data'])} stored (term, chunk) pairs; mean chunk length {avgdl:.1f} terms.\n\n"
              f"Query \"{LEXICAL_QUERY}\" -> {' · '.join(terms)}\n\n| Term | df | idf | First postings (chunk: stored score) |"
              "\n|---|---|---|---|")
    for t in terms:
        tid = bm25.vocab[t]
        lo, hi = stored["indptr"][tid], stored["indptr"][tid + 1]
        posts = ", ".join(f"{chunks[stored['indices'][j]]['chunk_id']}: {stored['data'][j]:.3f}"
                          for j in range(lo, min(hi, lo + 3)))
        md.append(f"| `{t}` | {df[t]} | {idf[t]:.3f} | {posts} |")

    scores = bm25.scores(LEXICAL_QUERY)
    top = int(np.argmax(scores))
    tf = collections.Counter(docs[top])
    dl = len(docs[top])
    md.append(f"\n## 3. Ranking formulas on the top BM25 chunk {name(top)}\n\nLength {dl} terms.\n\n"
              "BM25 (Lucene): idf(t) · tf / (tf + k1 · (1 − b + b · dl / avgdl)), idf = ln(1 + (N − df + 0.5) / (df + 0.5))"
              "\n\n| Term | tf | idf | BM25 part |\n|---|---|---|---|")
    total = 0.0
    for t in terms:
        if tf[t]:
            part = idf[t] * tf[t] / (tf[t] + K1 * (1 - B + B * dl / avgdl))
            total += part
            md.append(f"| `{t}` | {tf[t]} | {idf[t]:.3f} | {part:.3f} |")
    md.append(f"| **sum** | | | **{total:.3f}** (bm25s: {scores[top]:.3f}) |")

    tfidf = TfIdf(chunks, spec)
    vec = tfidf.vectorizer
    qv, dv = vec.transform([LEXICAL_QUERY]).toarray()[0], tfidf.matrix[top].toarray()[0]
    md.append("\nTF-IDF cosine (scikit-learn: tf = 1 + ln tf, idf = ln((1 + N) / (1 + df)) + 1, both vectors l2-normalised)"
              "\n\n| Term | weight in query | weight in chunk | product |\n|---|---|---|---|")
    cos = 0.0
    for t in dict.fromkeys(terms):
        j = vec.vocabulary_.get(t)
        if j is not None and dv[j]:
            cos += qv[j] * dv[j]
            md.append(f"| `{t}` | {qv[j]:.3f} | {dv[j]:.3f} | {qv[j] * dv[j]:.4f} |")
    ranks = {m: int((s > s[top]).sum()) + 1 for m, s in (("bm25", scores), ("tfidf", tfidf.scores(LEXICAL_QUERY)))}
    md.append(f"| **cosine** | | | **{cos:.4f}** (library: {tfidf.scores(LEXICAL_QUERY)[top]:.4f}) |\n\n"
              f"Rank of this chunk: BM25 {ranks['bm25']}, TF-IDF {ranks['tfidf']}.")

    qs = {json.loads(line)["query_id"]: json.loads(line) for line in
          (DATA / "benchmark" / "retrieval" / "dev.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()}
    q = qs[XL_QUERY]["text"]
    emb = index.manifest["embedding"]
    qvec = Embedder(emb["model"], emb["revision"]).encode_queries([q])[0]
    dense = index.vectors @ qvec
    md.append(f"\n## 4. Dense retrieval, cross-language query {XL_QUERY}: \"{q}\"\n\n| Rank | BM25 (score) | e5 (cosine) |"
              "\n|---|---|---|")
    bq = bm25.scores(q)
    for r, (i, j) in enumerate(zip(np.argsort(-bq)[:5], np.argsort(-dense)[:5]), 1):
        md.append(f"| {r} | {name(i)} {bq[i]:.2f} | {name(j)} {dense[j]:.3f} |")

    from sklearn.cluster import KMeans

    vecs = index.vectors
    km = KMeans(8, n_init=4, random_state=0).fit(vecs)
    md.append("\n## 5. IVF: 8 k-means lists of the KB vectors\n\n| List | Chunks | Device categories |\n|---|---|---|")
    for c in range(8):
        members = np.where(km.labels_ == c)[0]
        cats = collections.Counter(x for i in members for x in (chunks[i].get("category_ids") or ["?"]))
        md.append(f"| {c} | {len(members)} | {', '.join(f'{k} {v}' for k, v in cats.most_common(3))} |")
    lq = Embedder(emb["model"], emb["revision"]).encode_queries([LEXICAL_QUERY])[0]
    probe = np.argsort(-(km.cluster_centers_ @ lq))[:3]
    md.append(f"\nQuery \"{LEXICAL_QUERY}\": nearest lists {', '.join(map(str, probe))}; with nprobe 3 it compares "
              f"{int(np.isin(km.labels_, probe).sum())} of {n} chunks.")

    md.append("\n## 6. HNSW idea: greedy walk from a television chunk\n")
    sim = vecs @ lq
    start = next(i for i, c in enumerate(chunks) if "television" in (c.get("category_ids") or []))

    def graph(nodes: np.ndarray, m: int = 6) -> dict[int, list[int]]:
        s = vecs[nodes] @ vecs[nodes].T
        np.fill_diagonal(s, -9)
        return {int(nodes[a]): [int(nodes[b]) for b in np.argsort(-s[a])[:m]] for a in range(len(nodes))}

    def walk(g: dict, cur: int, label: str, steps: list) -> tuple[int, int]:
        compared = 0
        steps.append(f"- [{label}] start {sim[cur]:.3f} {name(cur)}")
        while True:
            compared += len(g[cur])
            best = max(g[cur], key=lambda j: sim[j])
            if sim[best] <= sim[cur]:
                return cur, compared
            cur = best
            steps.append(f"- [{label}] -> {sim[cur]:.3f} {name(cur)}")

    steps: list[str] = []
    end, c0 = walk(graph(np.arange(n)), start, "one layer", steps)
    md += ["One layer, 6 neighbours per chunk:", *steps,
           f"\nStopped at rank {int((sim > sim[end]).sum()) + 1}, {c0} comparisons.\n"]
    rng = np.random.default_rng(0)
    upper = np.sort(rng.choice(n, n // 16, replace=False))
    start_up = next(int(i) for i in upper if "television" in (chunks[i].get("category_ids") or []))
    steps = []
    mid, c1 = walk(graph(upper), start_up, "upper layer", steps)
    end, c2 = walk(graph(np.arange(n)), mid, "lower layer", steps)
    md += [f"Upper layer of {len(upper)} chunks, then the full layer:", *steps,
           f"\nStopped at rank {int((sim > sim[end]).sum()) + 1}, {c1 + c2} comparisons (exact search: {n})."]

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
