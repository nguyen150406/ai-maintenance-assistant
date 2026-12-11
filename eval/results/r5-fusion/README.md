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
