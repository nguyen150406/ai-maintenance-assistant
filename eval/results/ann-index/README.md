# ann-index (AMA-171): exact search, IVF and HNSW over the e5 vectors

**Decision: keep exact search** (decision K6 in `docs/04-ai/data-knowledge-base.md`). On the KB, exact search takes 0.03 ms per query, and every approximate setting that saves time loses part of the top 10. The indexes start to pay at 100k vectors and more.

- **Question:** what do IVF and HNSW cost in quality and gain in speed against exact search, on our vectors and at larger sizes?
- **Why:** the course asks for a comparison of index structures, with IVF and HNSW as its example.

## Setup

- **Vectors:** `multilingual-e5-small`, 384 dimensions, normalised, inner product (= cosine).
- **Collections:**
  1. **KB:** the 1,349 chunk vectors of `kb-2026-12-10-53593f` and the 50 dev queries. Section scores by MaxP over the top 200 chunks, dev qrels `d92a3874`.
  2. **Cranfield:** 1,400 abstracts and 225 queries, top 100 documents without each query's source document (card `cranfield`).
  3. **Synthetic, 10k / 100k / 1M:** each vector is a random KB or Cranfield vector plus Gaussian noise of norm about 0.5, renormalised (seed 0). Queries are the 275 real query vectors. No qrels: only agreement with exact search, speed, build time and size.
- **Indexes (faiss 1.16.1):**
  - *Flat:* `IndexFlatIP`, exact.
  - *IVF:* `IndexIVFFlat`, k-means into `nlist` lists: 32 for the two small collections, 4√N for the synthetic ones. `nprobe` swept 1–128.
  - *HNSW:* `IndexHNSWFlat` in two builds, M 16 / efConstruction 40 (faiss's defaults) and M 32 / efConstruction 200. `efSearch` swept 8–256.
- **Measures:**
  - *overlap@10:* the share of the exact top 10 found (the "recall@10" of ANN benchmarks).
  - *sim ratio@10:* the summed similarity of the returned top 10 over that of the exact top 10.
  - *comparisons:* vectors compared per query, from faiss's counters.
  - *Latency:* one query at a time on one thread, median and p95, best of 3 calls.
  - *Build time:* all 10 cores of the M4.
  - *Course metrics* on the real collections, at depth 100 (KB: sections from the top 200 chunks). faiss does not raise `efSearch` to k: with `efSearch` below k, HNSW returns fewer results, and so does IVF with few probes. P@100 is over what is returned.
- **Command:** `cd data && uv run python -m pipeline.ann`. Query encoding runs in its own process: torch and faiss each bring an OpenMP runtime, and on macOS the second one aborts the process. Commit 602261e, clean tree; the Cranfield part was measured again at bdcf81a (`--cranfield-only`) after the source documents were left out. No LLM call.

## Results

### On the real collections (1.3k–1.4k vectors)

| Setting | overlap@10 KB / Cranfield | Comparisons KB / Cran. | p50 ms KB / Cran. | KB MAP@100 | KB nDCG@10 | Cran. MAP@100 | Cran. nDCG@10 |
|---|---|---|---|---|---|---|---|
| Flat (exact) | 1.000 / 1.000 | 1,349 / 1,400 | 0.029 / 0.030 | 0.304 | 0.406 | 0.320 | 0.395 |
| IVF 32, nprobe 1 | 0.584 / 0.484 | 70 / 56 | 0.005 / 0.004 | 0.217 | 0.346 | 0.249 | 0.311 |
| IVF 32, nprobe 4 | 0.914 / 0.795 | 223 / 198 | 0.008 / 0.007 | 0.291 | 0.400 | 0.306 | 0.382 |
| IVF 32, nprobe 8 | 0.978 / 0.916 | 404 / 382 | 0.012 / 0.011 | 0.300 | 0.402 | 0.317 | 0.394 |
| IVF 32, nprobe 16 | 0.998 / 0.976 | 747 / 759 | 0.020 / 0.019 | 0.304 | 0.408 | 0.317 | 0.393 |
| HNSW 16/40, ef 16 | 0.918 / 0.914 | 150 / 218 | 0.006 / 0.008 | 0.303 | 0.411 | 0.330 | 0.403 |
| HNSW 16/40, ef 64 | 0.980 / 0.989 | 296 / 501 | 0.013 / 0.017 | 0.298 | 0.401 | 0.321 | 0.396 |
| HNSW 32/200, ef 16 | 0.932 / 0.946 | 245 / 338 | 0.008 / 0.010 | 0.297 | 0.402 | 0.326 | 0.398 |
| HNSW 32/200, ef 64 | 0.994 / 0.997 | 477 / 735 | 0.017 / 0.022 | 0.304 | 0.407 | 0.320 | 0.396 |

All settings and all course metrics (P, R, F1 at 10 and 100) are in `summary.md`.

### At scale (synthetic, 275 queries)

| Vectors | Setting | overlap@10 | sim ratio@10 | p50 ms | Speed-up | Build s | Index size |
|---|---|---|---|---|---|---|---|
| 100k | Flat | 1.000 | 1.000 | 2.23 | 1× | 0.01 | 154 MB |
| 100k | IVF 1,264, nprobe 32 | 0.938 | 0.9997 | 0.142 | 16× | 0.9 | 156 MB |
| 100k | HNSW 32/200, ef 64 | 0.950 | 0.9997 | 0.086 | 26× | 12.0 | 181 MB |
| 1M | Flat | 1.000 | 1.000 | 23.5 | 1× | 0.1 | 1,536 MB |
| 1M | IVF 4,000, nprobe 16 | 0.931 | 0.9997 | 0.220 | 107× | 26 | 1,550 MB |
| 1M | IVF 4,000, nprobe 64 | 0.990 | 1.000 | 0.622 | 38× | 26 | 1,550 MB |
| 1M | HNSW 32/200, ef 64 | 0.803 | 0.998 | 0.071 | 332× | 133 | 1,808 MB |
| 1M | HNSW 32/200, ef 256 | 0.928 | 0.999 | 0.410 | 57× | 133 | 1,808 MB |
| 1M | HNSW 16/40, ef 256 | 0.712 | 0.997 | 0.188 | 125× | 21 | 1,680 MB |

## Reading

- **The trade-off is the one the theory says.**
  - Exact search compares every vector.
  - IVF compares only the vectors of the probed lists, and misses neighbours that k-means put in another list.
  - HNSW follows a neighbour graph and compares a few hundred vectors.
  - On the two real collections, HNSW reaches the same overlap with fewer comparisons than IVF. For example, on Cranfield HNSW 16/40 ef 16 finds 0.914 of the top 10 with 218 comparisons; IVF nprobe 8 needs 382 for 0.916.
- **Low overlap does cost retrieval quality.** IVF nprobe 1 loses 0.087 MAP on the KB and 0.071 on Cranfield. From about 0.95 overlap on, MAP and nDCG stay within 0.01 of exact search, in either direction: a neighbour that is not found is replaced by one almost as close (sim ratio ≥ 0.999). No significance test was run on these differences.
- **At 1k vectors no index is worth it.** The approximate settings save at most 0.025 ms per query. The dense branch as a whole takes about 35 ms per query on a laptop CPU, almost all of it encoding the query (R3), so the saving is invisible, and exact search keeps every comparison explainable.
- **From 100k up, exact search takes milliseconds per query** and grows linearly: 2.2 ms at 100k, 23.5 ms at 1M, on one thread. IVF and HNSW keep it under 0.7 ms at over 0.9 overlap.
- **On this synthetic data IVF beats HNSW at 1M for high overlap.** This does not transfer to real data as is:
  - the vectors are noisy copies of 2,749 real ones, which is exactly the clustered structure k-means recovers;
  - many copies of a seed are almost equally close to a query, so overlap@10 counts ties as misses. The sim ratio (≥ 0.997 for every setting in the table) shows that what HNSW returns is nearly as close.
  - Public ANN benchmarks on real million-scale collections usually put HNSW ahead at high recall; this card cannot confirm or refute that.
- **HNSW needs its build parameters.** At 1M, faiss's defaults (M 16, efConstruction 40) reach only 0.71 overlap; M 32 / 200 reaches 0.93, for 6× the build time and 8% more memory. IVF builds fastest.

## Limits

- Latency is on one machine (M4, one thread for search). Overlap depends on the data; the synthetic part measures speed and scaling, not quality.
- `pgvector`, the database of the app, offers both IVFFlat and HNSW with the same parameters under other names (`lists`, `probes`, `m`, `ef_construction`, `ef_search`). This card used faiss for speed of experiment; pgvector's numbers would differ in latency.
