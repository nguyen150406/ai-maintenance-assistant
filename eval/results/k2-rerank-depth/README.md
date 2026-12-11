# k2-rerank-depth (K2, reranker depth and length; RQ3)

- Question: how do the number of reranked sections (top-N) and the reranker's max length trade nDCG@10 against CPU latency, and does any setting keep a significant gain within the 2 s p95 budget?
- Baseline: `current-best` = `hybrid-e5-small` (no reranker), kept by K1.
- Reranker: `BAAI/bge-reranker-v2-m3`, the highest K1 dev nDCG@10. The K1 card fixed this choice before its numbers.
- Candidates (6, one table, Holm across them): `hybrid-e5-small-k2-n<N>-l<len>` with N ∈ {10, 20, 50} and len ∈ {256, 512}. `n20-l512` is K1's `hybrid-e5-small-rerank20` under a K2 name. Top 100 is left out: it needs a GPU.
- Fixed: index `kb-2026-12-10-53593f`, dev split (50 queries), no filter, no variant, qrels with the R1/R2 pool extension. Quality runs use the shared reranker cache. Latency is timed separately with `--latency --device cpu` on the same laptop as K1 (AMD Ryzen 7 7435HS, 16 threads, no GPU), with the reranker cache off, and with no other job running.
- Latency budget, fixed before running: retrieval ≤ 2 s p95 per query on that CPU (NFR-06).
- Primary metric: nDCG@10. Secondary: CPU latency p50 and p95, MRR@10, judged@10, and the first stage's recall@N (the ceiling of a top-N reranker): recall@10 0.325, recall@20 0.467, recall@50 0.693 (from K1's baseline run). Plot: nDCG@10 against p95 latency.
- Expected effect and why:
  - Quality rises with N up to the point where the extra sections are mostly irrelevant, and drops a little at 256 tokens, which cuts longer chunks.
  - Latency grows about linearly with the number of (query, chunk) pairs and with length. K1 measured about 1 s per query-chunk pair at 512 tokens, 21.5 s p50 for top 20. Even `n10-l256` is therefore expected at several seconds.
  - So no setting is likely to fit the budget on this CPU. The table still gives the quality–latency curve for a GPU or a smaller reranker later.
- Decision rule: a setting replaces the baseline if Holm p < 0.05, the 95% CI excludes 0, and p95 ≤ 2 s. If several pass, the fastest among those within the MDE of the best. Otherwise `current-best` stays. judged@10 ≥ 0.9 before trusting a score; below that, the run goes to M1 for pooling first.
- Cost: no download; about 3,000 new (query, chunk) scores for the quality runs, mostly at top 50; 6 CPU latency runs (top 50 at 512 is about 1 minute per query, so about 1 hour); no LLM call.
- Result (after the run): below.

## Result (dev, 50 queries, harness commit ce89b6a, not dirty)

judged@10 ≥ 0.962 for every run (top 50: 0.962; others ≥ 0.992). Latency: `--latency --device cpu`, reranker cache off, run alone on the laptop in the card.

| System | top-N | max len | first-stage recall@N | nDCG@10 | Δ | 95% CI | p (Holm) | W/T/L | MDE | CPU p50 / p95 |
|---|---|---|---|---|---|---|---|---|---|---|
| `hybrid-e5-small` | — | — | — | 0.445 | | | | | | 39 ms / 44 ms (K1) |
| `…-k2-n10-l256` | 10 | 256 | 0.325 | 0.484 | +0.039 | [+0.001, +0.074] | 0.050 | 33/6/11 | 0.053 | 7.6 s / 8.9 s |
| `…-k2-n10-l512` | 10 | 512 | 0.325 | 0.489 | +0.044 | [+0.008, +0.078] | 0.050 | 33/6/11 | 0.051 | 9.9 s / 13.0 s |
| `…-k2-n20-l256` | 20 | 256 | 0.467 | 0.524 | +0.079 | [+0.013, +0.139] | 0.050 | 35/5/10 | 0.090 | 13.3 s / 15.4 s |
| `…-k2-n20-l512` | 20 | 512 | 0.467 | 0.538 | +0.093 | [+0.037, +0.147] | **0.005** | 35/5/10 | 0.078 | 17.1 s / 20.5 s |
| `…-k2-n50-l256` | 50 | 256 | 0.693 | 0.587 | +0.142 | [+0.061, +0.216] | **0.003** | 36/5/9 | 0.112 | 29.1 s / 35.9 s |
| `…-k2-n50-l512` | 50 | 512 | 0.693 | **0.589** | **+0.144** | [+0.062, +0.219] | **0.003** | 37/4/9 | 0.112 | 33.7 s / 42.3 s |

nDCG@10 against p95 latency (the plot asked for, as numbers): 8.9 s → 0.484, 13.0 s → 0.489, 15.4 s → 0.524, 20.5 s → 0.538, 35.9 s → 0.587, 42.3 s → 0.589.
- **Measurement spread.** `n20-l512` has the same configuration as K1's `hybrid-e5-small-rerank20`, which took 21.5 s / 27.2 s in K1's session. Latency on this laptop therefore varies by about 20 % between sessions; the ranking of the settings is far larger than that.
- **Comparison tables.** `compare-hybrid-e5-small-*.md`.

Δ by language (descriptive): `vi+` (29) gains at every setting, from +0.075 (top 10) to +0.217 (top 50, 512). `en` (8) gains from +0.046 to +0.178. **`vi-` (13) loses at every setting, from −0.030 to −0.092.** By query type: error code (8) +0.09 to +0.27, symptom (30) +0.04 to +0.14, how-to (5) −0.04 to −0.10.

**Decision.**
- Three settings pass the quality test: top 20 at 512, and top 50 at both lengths. Top 10, and top 20 at 256, miss it narrowly (Holm p 0.050).
- **No setting fits the 2 s p95 budget on this CPU:** the cheapest, `n10-l256`, takes 8.9 s p95.
- **`current-best` stays `hybrid-e5-small`.**
- For the record, if latency did not matter: top 50 is the best setting, and length 256 is as good as 512 at top 50 (within 0.002), about 15 % faster.

**What the per-query differences show.**
- **Depth matters more than length.** The first stage's recall@N rises from 0.47 at top 20 to 0.69 at top 50, and the reranker reaches the extra relevant sections:
  - `q-dev-047` ("my aircon makes a loud clanking sound at night"; no relevant section in the first stage's top 20) 0 → 0.47 at top 50;
  - `q-dev-002` ("may giat lg bao OE") 0.53 → 0.87;
  - `q-dev-038` ("tivi bị chớp hình") 0.59 → 0.90;
  - `q-dev-005` ("loi A3 dieu hoa daikin") 0.70 → 0.97.
  Length 256 costs little: the small time difference between 256 and 512 suggests most chunks are shorter than 256 tokens anyway (not checked directly).
- **Unaccented long sentences get worse with depth.** A likely cause, not checked: more candidates bring more accented passages that the reranker prefers to the relevant ones:
  - `q-dev-049` (0.76 baseline) 0.36 at top 20 → 0 at top 50;
  - `q-dev-011` (0.72) 0.25 → 0.
  This is the K1 pattern again: a reranker needs accent restoration in front of it for `vi-` queries.
- **The latency is the cross-encoder.** It grows with the number of (query, chunk) pairs. Top 50 scores 2,661 pairs over the 50 queries, about 53 per query. That is about 0.55 s per pair at 256 tokens and 0.65 s at 512, so top 10 is about 14 pairs. A 2 s budget allows about 3 pairs, well below top 10, which already misses significance.

**Options for later (not candidates of this card):**
- run the reranker on a GPU or with an ONNX/int8 build;
- use a smaller cross-encoder;
- rerank only when the first stage looks uncertain, which is G5's signal.
Each needs its own card.
