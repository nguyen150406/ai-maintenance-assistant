# r5-fusion (R5, fusion of BM25 and dense; RQ1)

- Question: does another fusion than RRF k = 60 over the top 100 of each retriever help the hybrid, and does the R2 BM25 setting help inside it?
- Baseline: `current-best` = `hybrid-e5-small` (BM25 `syllable+fold` default k1 1.5, b 0.75 + `multilingual-e5-small`, RRF k = 60, depth 100). `hybrid-rrf60-d100` is the same system under the family's name; it ranks identically.
- First stages, fixed by the earlier experiments: dense `multilingual-e5-small` (R3 kept it); BM25 `syllable+fold`, with two settings because R2 left it open: default, and k1 0.9, b 0.4 (`-k0.9-b0.4`), its cross-validated choice.
- Family RRF (12 systems, `hybrid-rrf*`): k = 10 / 30 / 60 × depth 50 / 100 × the two BM25 settings.
- Family CC (18 systems, `hybrid-cc-*`): convex combination of min-max normalised scores, BM25 weight α = 0.1 to 0.9 in steps of 0.1, dense weight 1 − α, depth 100 × the two BM25 settings.
- Fixed: index `kb-2026-12-10-53593f`, dev split (50 queries), depth 100 in the run file, no filter, no variant. Qrels: `data/benchmark/retrieval/qrels/dev.qrels` with the R1/R2 pool extension.
- Selection: per family, 5-fold cross-validation (`pipeline cv`, folds from seed 0), as in R2: in each fold the setting with the best mean nDCG@10 on the other four folds scores the held-out fold, and the held-out scores are tested against the baseline (paired randomization test, bootstrap CI). Holm across the two families. The setting chosen in most folds is the one reported. Its full-dev `compare` table is shown too, but it is optimistic.
- Primary metric: nDCG@10. Secondary: recall@10, MRR@10, recall@100, judged@10; deltas per `query_type` and `language` (descriptive).
- Noise floor (E0): MDE about 0.09 nDCG@10 between different systems; fusion settings of the same two first stages rank most queries alike, so smaller differences can be detected.
- Expected effect and why: small. RRF k and depth change the order only where BM25 and dense disagree; CC uses the score gaps that RRF ignores, which can help when one retriever is confident (an error code that BM25 matches exactly), but min-max scores are noisy over 100 candidates. A gain from CC is more likely than from RRF k.
- Decision rule: a family's cross-validated setting replaces the baseline only if its Holm-adjusted p < 0.05 and the 95% CI excludes 0. If both pass, the one with the higher cross-validated mean. Otherwise `current-best` stays RRF k = 60, depth 100, default BM25 (simpler: no tuned constants). Fusion costs nothing measurable, so latency does not decide. judged@10 ≥ 0.9 before trusting a score; below that, the run goes to M1 for pooling first.
- Cost: 30 runs with cached passage vectors; BM25 and query encoding live on CPU; no download, no LLM call.
- Result (after the run): below.

## Result (dev, 50 queries, harness commit 17ebd40, not dirty)

All 31 runs have judged@10 ≥ 0.996. The baseline scores 0.4451, as in E0. Every setting lies between 0.375 and 0.455 nDCG@10; the RRF family spans only 0.440 to 0.455.

Cross-validated selection (5 folds, seed 0; per-fold tables in `cv-hybrid-rrf-ndcg@10-dev.md` and `cv-hybrid-cc--ndcg@10-dev.md`), Holm across the two families:

| Family | Setting chosen (folds) | CV mean | Baseline | Δ | 95% CI | p | p (Holm) | W/T/L |
|---|---|---|---|---|---|---|---|---|
| RRF (12) | k 10, depth 100, BM25 k1 0.9 b 0.4 (2 of 5; k 30 d 100 default BM25 in 2) | 0.443 | 0.445 | −0.002 | [−0.019, +0.016] | 0.827 | 0.950 | 16/14/20 |
| CC (18) | α 0.4, BM25 k1 0.9 b 0.4 (3 of 5) | 0.435 | 0.445 | −0.010 | [−0.036, +0.016] | 0.475 | 0.950 | 21/4/25 |

Full dev, the two settings chosen most often against `hybrid-e5-small` (optimistic: the same queries chose them; `compare-hybrid-e5-small-ndcg@10-dev-by-*.md`): `hybrid-rrf10-d100-k0.9-b0.4` 0.455 (+0.010, CI [−0.011, +0.032], Holm p 0.74) and `hybrid-cc-a0.4-k0.9-b0.4` 0.454 (+0.009, CI [−0.018, +0.035], Holm p 0.74). The MDE between fusion settings is 0.03–0.04, much smaller than E0's 0.09 between different systems, and still not reached.

CC by α, nDCG@10 (default BM25 / BM25 k1 0.9 b 0.4): 0.1 0.437 / 0.435 · 0.3 0.439 / 0.444 · 0.4 0.429 / 0.454 · 0.5 0.429 / 0.450 · 0.6 0.413 / 0.429 · 0.7 0.396 / 0.412 · 0.9 0.375 / 0.393. More than half the weight on BM25 loses up to 0.07.

**Decision.** Neither family passes the rule: the cross-validated estimates are at or below the baseline. **`current-best` stays `hybrid-e5-small`** (RRF k = 60, depth 100, default BM25): no tuned constants. Depth 50 lowers recall@100 (0.788 against 0.814) for no gain at the top, so depth 100 stays too. `data/configs/kb.yaml` is not changed by R5; the lexical block (still `v1`) is for M1 to update with the R1/R2 analyzer when the index is rebuilt.

**What the per-query differences show (for R6).** The best BM25 weight changes from query to query, even among error-code queries:
- `q-dev-005` ("loi A3 dieu hoa daikin"): BM25-heavy CC (α 0.9) 0.87 against 0.60; dense-heavy (α 0.1) 0.27.
- `q-dev-002` ("may giat lg bao OE", the user types the letter O for LG's 0E) and `q-dev-025` ("máy giặt cứ hiện dE", no brand): dense-heavy (α 0.1) 0.69 and 0.70 against 0.22 and 0.27; likely because BM25 cannot match the misread code and, without a brand, matches the code of several brands (not checked section by section).
- `q-dev-011` ("thao tam loc bui dieu hoa ra rua sao cho dung", how-to without diacritics) loses in all 18 CC settings (0.72 down to 0.13–0.59) and is the largest loser in 16 of them. A likely cause: min-max scaling stretches a weak BM25 list to the same 0–1 range as a strong one, which rank-based RRF does not.

So a fixed weight cannot serve both kinds of code query. R6 should raise the BM25 weight only when the detected code exists in the vocabulary for the detected brand, and fall back to dense when the code is unknown or misread (`OE`, `dE` without a brand).
