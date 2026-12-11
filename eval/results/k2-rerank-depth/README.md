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
