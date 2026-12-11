# r3-embedders (R3, embedding model selection; RQ1)

- Question: which multilingual embedding model should replace the `multilingual-e5-small` placeholder in the dense retriever (and so in the hybrid that R5 tunes)?
- Baseline: `dense-e5-small`. Candidates: `dense-bge-m3`, `dense-e5-large-instruct`, `dense-qwen3-0.6b` (system files in `eval/systems/`, revisions pinned). `dense-openai-3-small` is M3's paid reference and joins the same table when its run exists. Not run: `dense-gte-multilingual-base`, which needs `trust_remote_code` (code downloaded from the Hub, not pinned by the revision); it is added only after a team decision, written here.
- Fixed: index `kb-2026-12-10-53593f`, dev split (50 queries), depth 100, harness defaults, prompts from `data/pipeline/models.py`. Qrels: `data/benchmark/retrieval/qrels/dev.qrels` (Claude's labels, provisional until the blind-check kappa is in). Variants `nodiac` and `xl` are scored with the same qrels.
- Primary metric: nDCG@10. Secondary: recall@100 (first-stage ceiling for fusion and reranking), recall@10, MRR@10, judged@10; deltas per `language` stratum (descriptive); query-encoding latency on a laptop CPU (`--latency --device cpu`).
- Noise floor (E0): with 50 dev queries the MDE is about **0.09 nDCG@10**. A difference below that is reported as "not significant" with the MDE.
- Expected effect and why: the three candidates are 5× larger than e5-small and stronger on multilingual benchmarks, so a gain is expected, largest on English (`en`) and cross-language (`xl`) queries. Unaccented Vietnamese (`vi-`, `nodiac`) may gain less: all four models saw little Vietnamese without diacritics. Gains around the MDE are likely, so the latency budget may decide.
- Decision rule: a candidate replaces `dense-e5-small` only if Holm p < 0.05 and the 95% CI excludes 0 on nDCG@10 dev, all candidates in one table, and query encoding keeps retrieval ≤ 2 s p95 on a laptop CPU. If several pass, the one with the highest mean; if the best two are within the MDE of each other, the cheaper one. If none passes, keep e5-small. judged@10 ≥ 0.9 before trusting a score.
- Cost: model downloads (e5-small 0.5 GB, bge-m3 2.3 GB, e5-large-instruct 2.2 GB, Qwen3-0.6B 1.2 GB); passage vectors come from the shared cache, queries are encoded live; no LLM call.
- Error analysis (one query group each, after the run): M1 queries without diacritics, M2 English and cross-language queries, M3 error-code and model queries.
- Result (after the run): below.

## Result (dev, 50 queries, harness commit c552133, not dirty; qrels on main, 3,003 judgments)

Passage vectors from the shared cache; queries encoded live on a laptop CPU (16 threads, no GPU build of torch). Latency is `--latency --device cpu` (3 warm-up queries, then every query timed): query encoding plus the dense search.

| System | nDCG@10 | Δ | 95% CI | p (Holm) | W/T/L | MDE | recall@100 | judged@10 | p50 / p95 ms |
|---|---|---|---|---|---|---|---|---|---|
| `dense-e5-small` | 0.421 | | | | | | 0.750 | 1.00 | 35 / 41 |
| `dense-bge-m3` | 0.491 | +0.070 | [−0.003, +0.148] | 0.222 | 25/3/22 | 0.109 | 0.821 | 1.00 | 247 / 275 |
| `dense-e5-large-instruct` | 0.485 | +0.063 | [−0.005, +0.130] | 0.222 | 31/3/16 | 0.098 | 0.748 | 1.00 | 1,041 / 1,241 |
| `dense-qwen3-0.6b` | 0.486 | +0.064 | [−0.016, +0.147] | 0.222 | 27/1/22 | 0.119 | 0.817 | 0.99 | 1,439 / 1,851 |

recall@100 (Holm across the three): bge-m3 +0.070 [+0.007, +0.133], p 0.107; Qwen3 +0.067, p 0.216; e5-large-instruct −0.002. Full tables: `compare-dense-e5-small-*.md`, `summary.csv`.

Δ nDCG@10 by language (descriptive, no test):

| language | n | bge-m3 | e5-large-instruct | Qwen3-0.6B |
|---|---|---|---|---|
| `en` | 8 | +0.265 | +0.076 | +0.319 |
| `vi+` | 29 | +0.096 | +0.125 | +0.000 |
| `vi-` | 13 | −0.111 | −0.084 | +0.050 |

**Variants (provisional: judged@10 below 0.9).** Same qrels, reworded queries.

| Variant | n | e5-small | bge-m3 | e5-large-instruct | Qwen3-0.6B | judged@10 (e5-small / bge-m3 / e5-l / Qwen3) |
|---|---|---|---|---|---|---|
| `xl` | 50 | 0.271 | 0.572 (+0.301, Holm p < 0.001) | 0.320 (+0.049, p 0.106) | 0.614 (+0.343, Holm p < 0.001) | 0.49 / 0.84 / 0.52 / 0.84 |
| `nodiac` | 29 | 0.232 | 0.228 (−0.004) | 0.220 (−0.012) | 0.231 (−0.002) | 0.50 / 0.48 / 0.47 / 0.48 |

Only the bge-m3 hybrid was pooled on these variants, so the unjudged sections count as non-relevant and the baseline is scored lower than it is: the `xl` gain is an upper bound. The run files go to M1 for pooling; then this table is rescored from the cache.

**Decision.** No candidate passes the rule on the primary metric: all three gain 0.06–0.07 nDCG@10, below the MDE (0.10–0.12), Holm p 0.22, every CI includes 0. **`multilingual-e5-small` stays the dense model** (fastest by 7× to 40×, 118M). `eval/systems/current-best.yaml` (`hybrid-e5-small`, from E0) does not change. The revision is pinned in `data/configs/kb.yaml`; ADR-0008 records the decision.

**Surprises and what they mean for the next experiments.**
- The dev split cannot separate the three larger models from e5-small, but English and cross-language queries hint at a gap: bge-m3 and Qwen3 gain +0.26 to +0.34 on `en` (8 queries, descriptive) and on `xl` (provisional until pooled). e5-small keeps the query's language (below). If `xl` holds after pooling, this goes to Q3 (cross-lingual retrieval) and to the test contrasts (T1), with bge-m3 as the model to retest.
- bge-m3 has the best recall@100 (0.82), the ceiling a reranker works from, and fits the budget (p95 275 ms). If K1 needs more candidates in the top 50–100, bge-m3 is the first stage to try.
- e5-large-instruct and Qwen3 run in float16 / bfloat16 on CPU (the dtype of their configs), which is slow on x86: p95 1.2 s and 1.9 s, Qwen3 close to the 2 s budget before BM25, fusion or reranking. Loading them in float32 would likely be faster; not tested here.
- e5-small scores 0.421 here, 0.419 in E0: E0 used the qrels extended by the R1/R2 pool (PR #29, 3,555 judgments). When that PR merges, this experiment is rescored from the cache.

## Error analysis: English and cross-language queries (M2)

8 English dev queries, the 50 `xl` rewordings (42 to English, 8 to Vietnamese) and one Vietnamese query whose relevant sections are half English (`q-dev-034`). The KB is 782 Vietnamese and 288 English sections; the relevant sections of the English dev queries are almost all Vietnamese (repair cards and Vietnamese service pages).

| Class | Seen in (top 10, not counted exactly) | Examples |
|---|---|---|
| Language mismatch: the model ranks sections in the query's language above relevant ones in the other language | e5-small: most English queries; bge-m3 and Qwen3: rare | `q-dev-008` (Samsung fridge "OF OF"): e5-small returns only English Samsung pages, nDCG 0.16; bge-m3 0.87 and Qwen3 0.95 put the two Vietnamese grade-2 cards first. `q-dev-041` (TV drops wifi): e5-small 0.23, Qwen3 0.84. |
| Wrong device: the query names the device but the top results are another one | e5-small mainly, on English text | `q-dev-047` (aircon clanks at night): e5-small returns TV and washer sections, 0.00; bge-m3 0.77. Qwen3 ranks fridge-noise sections above the aircon-noise card, 0.35. `xl q-dev-043` ("aircon not cold"): e5-small returns fridge-cooling sections. |
| Wrong cause or code within the right device | all three | `xl q-dev-050` (Daikin stops after 3–4 min, light blinks): Qwen3 fills the top 5 with the U4 (grade 1) card instead of the E5 compressor card (grade 2), 0.49 vs e5-small 0.68. `q-dev-017` (top loader won't drain): bge-m3 puts "washer shaking" first, 0.36 vs Qwen3 0.80. |
| Answer missing from the KB or extraction | all three score low whatever the model | `q-dev-031` (fridge door shocks): one grade-2 section, inside a Panasonic list article; every model 0.00–0.09. `q-dev-013` (Samsung TV firmware): all three rank `src:samsung-vn-tv-update#s0001` first, but the document has one 214-character section, the page intro; the update steps were not extracted, so it is judged 0. `xl q-dev-022` (washer smells sour): no grade-2 section. |
| Tokenization, chunk too long | not seen in these queries | |

Vietnamese query, answer partly on English pages: `q-dev-034` (fridge door springs back open) has 13 Vietnamese and 10 English relevant sections. e5-small ranks the Vietnamese frost card third, below two non-relevant sections, and no English section in its top 5, 0.23. bge-m3 (0.67) and Qwen3 (0.64) put the frost card first; only bge-m3 brings an English grade-2 section ("door not closing", rank 5) into its top 5.

To the KB audit (D1): `src:samsung-vn-tv-update` (steps missing), `q-dev-031` (one grade-2 section, inside a list article), `q-dev-022` and `q-dev-047` (no grade-2 section in the qrels): missing content or missed by the pool.
