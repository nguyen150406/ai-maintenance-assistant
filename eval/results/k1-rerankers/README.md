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

## Result (dev, 50 queries, harness commit c472af3, not dirty)

judged@10 ≥ 0.988 for every run. The first stage's recall@20 is 0.467, which is the ceiling for every reranker.

| System | nDCG@10 | Δ | 95% CI | p | p (Holm) | W/T/L | MDE | MRR@10 | recall@10 | CPU latency p50 / p95 |
|---|---|---|---|---|---|---|---|---|---|---|
| `hybrid-e5-small` | 0.445 | | | | | | | 0.723 | 0.325 | 39 ms / 44 ms |
| `hybrid-e5-small-rerank20` (bge-reranker-v2-m3) | **0.538** | **+0.093** | [+0.037, +0.147] | 0.001 | **0.004** | 35/5/10 | 0.078 | 0.769 | 0.377 | 21.5 s / 27.2 s |
| `hybrid-e5-small-rerank20-qwen3` | 0.501 | +0.056 | [+0.011, +0.102] | 0.019 | 0.037 | 33/6/11 | 0.066 | 0.760 | 0.344 | > 107 s / > 249 s ¹ |
| `hybrid-e5-small-rerank20-vi` | 0.473 | +0.028 | [−0.046, +0.097] | 0.445 | 0.445 | 29/5/16 | 0.102 | 0.748 | 0.322 | 19.1 s / 24.3 s |

Latency is the whole retrieval per query (`--latency --device cpu`, reranker cache off) on the laptop in the card. ¹ Qwen3 was not timed with `--latency`. The model loads in bfloat16, which this CPU runs slowly, so a timed run would take hours. The numbers shown come from the quality run, where 698 of its pairs were already cached; they are lower bounds. MRR@10 gains are not significant (Holm p = 1.00 for all three). Tables: `compare-hybrid-e5-small-*.md`.

Δ nDCG@10 by language (descriptive): `en` (8) +0.086 / +0.087 / +0.073; `vi+` (29) +0.160 / +0.091 / +0.101; **`vi-` (13, no diacritics) −0.053 / −0.041 / −0.162** (bge / Qwen3 / vi). By query type: error code (8) +0.177 / +0.121 / +0.126; how-to (5) −0.053 / −0.012 / −0.118; symptom (30) +0.091 / +0.030 / +0.004.

**Decision.**
- bge-reranker-v2-m3 and Qwen3-Reranker pass the quality test (Holm p 0.004 and 0.037, CIs above 0). Vietnamese_Reranker does not.
- No candidate fits the latency budget: on this CPU the fastest takes 19 s at the median, against 2 s p95.
- **`current-best` stays `hybrid-e5-small`.**
- K2 runs on bge-reranker-v2-m3, the highest K1 nDCG@10, as fixed in this card. It tests whether top 10 or max length 256 can bring the latency down while keeping the gain.

**What the per-query differences show.**
- **The gains come from accented Vietnamese and English symptom and code queries.** Examples: `q-dev-025` ("máy giặt cứ hiện dE") 0.27 → 0.77 with all three; `q-dev-022` (washer smells sour after washing) 0.14 → 0.64 with bge; `q-dev-001` (Samsung 5C, water left in the drum) 0.39 → 0.69; `q-dev-017` (English, top-load washer won't drain) 0.44 → 0.72.
- **Long Vietnamese sentences typed without diacritics lose.** `q-dev-011` ("thao tam loc bui dieu hoa ra rua sao cho dung") goes 0.72 → 0.25 with bge. `q-dev-049` ("may lanh vua bat len la boc mui chua chua kho chiu") goes 0.76 → 0.36. A likely cause, not checked: the cross-encoders saw little unaccented Vietnamese in training, so the query no longer matches the accented passages. The first stage handles it through BM25 `syllable+fold`, which folds diacritics on both sides.
- **Vietnamese_Reranker is the weakest on unaccented queries.** It drops to 0 on five of them where the baseline scored 0.18 to 0.76: `q-dev-011`, `q-dev-028`, `q-dev-042`, `q-dev-045`, `q-dev-049`.
- **Short unaccented queries with a code or a brand still gain.** Examples: `q-dev-002` ("may giat lg bao OE") 0.22 → 0.53; `q-dev-010` ("reset tivi samsung") 0.52 → 0.78.
- **A reranker would need restored diacritics first.** On the `vi-` queries a reranker only pays off after a query-side fix such as accent restoration (Q2), which is M3's experiment and is not tested here.
