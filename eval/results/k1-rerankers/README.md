# k1-rerankers (K1, reranker selection; RQ3)

- Question: does a cross-encoder that reranks the top 20 sections of the current-best first stage rank the relevant sections higher, and which of the three candidates does it best within the latency budget?
- Baseline: `current-best` = `hybrid-e5-small` (BM25 `syllable+fold` + `multilingual-e5-small`, RRF k = 60, depth 100), kept by R5 and R6.
- Candidates (3, one table, Holm across them), all on that first stage, top 20 sections, max length 512, chunks scored and mapped to sections by MaxP (as in `System.rerank`):
  - `hybrid-e5-small-rerank20`: `BAAI/bge-reranker-v2-m3` (568M). This is M1's candidate; it is run here so that Holm covers all three.
  - `hybrid-e5-small-rerank20-vi`: `AITeamVN/Vietnamese_Reranker` (bge-reranker-v2-m3 fine-tuned on Vietnamese). It may be weaker on English passages.
  - `hybrid-e5-small-rerank20-qwen3`: `Qwen/Qwen3-Reranker-0.6B`, through sentence-transformers with the model's own template.
- Fixed: index `kb-2026-12-10-53593f`, dev split (50 queries), no filter, no variant, qrels with the R1/R2 pool extension. Quality runs use the shared reranker score cache. Latency is measured separately: `--latency --device cpu` on one laptop (AMD Ryzen 7 7435HS, 16 threads, no GPU), 3 warm-up queries, reranker cache off.
- Primary metric: nDCG@10. Secondary: MRR@10, recall@10, judged@10, and latency p50 and p95 on CPU. Strata (descriptive): `language` (`vi+`, `vi-` = no diacritics, `en`) and `query_type` (error code).
- Expected effect and why: positive. The first stage ranks sections by bag-of-words and a small bi-encoder; a cross-encoder reads the query and the chunk together. The ceiling is the first stage's recall@20, since a reranker can only reorder what it gets. Risk: a reranker weaker than the first stage on English passages or on short codes can lose.
- Decision rule: a candidate replaces the baseline if Holm p < 0.05, the 95% CI excludes 0, and retrieval p95 on CPU ≤ 2 s. If several pass, the highest mean; within the MDE of each other, the faster. Otherwise `current-best` stays. judged@10 ≥ 0.9 before trusting a score; below that, the run goes to M1 for pooling first.
- K2 (fixed now, before the K1 numbers): K2 runs on the candidate with the highest K1 dev nDCG@10, whether or not it passes. K2 asks whether a cheaper setting (top 10, max length 256) keeps the gain within the budget, so a candidate that wins on quality but fails on latency is exactly the one to try.
- Cost: downloads of about 5 GB (three rerankers), 3 cached-mode runs, 3 CPU latency runs; no LLM call.
- Result (after the run): below.
