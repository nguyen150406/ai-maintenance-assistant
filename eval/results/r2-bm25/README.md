# r2-bm25 (R2, BM25 k1 and b; RQ1)

- Question: do other BM25 parameters than the default (k1 = 1.5, b = 0.75) help on this KB, once the analyzer is fixed?
- Analyzers: the two best of R1 by dev nDCG@10, `syllable+fold+stop` (0.367) and `syllable+fold` (0.365); no R1 analyzer beat `bm25-v1` significantly, so R2 tunes the two that lead and share the lexical branch of `current-best`.
- Grid per analyzer (16): k1 = 0.9 / 1.2 / 1.5 / 2.0 × b = 0.4 / 0.6 / 0.75 / 0.9, files `r2-<analyzer>-k<k1>-b<b>`.
- Baseline per analyzer: the default k1 = 1.5, b = 0.75 (`r2-<analyzer>-k1.5-b0.75`, the same ranking as the R1 run). The Jira task says k1 = 1.2; the index, R1 and every earlier run use 1.5 (bm25s default), so 1.5 is the baseline and 1.2 is in the grid.
- Fixed: index `kb-2026-12-10-53593f`, dev split, depth 100, no filter, no variant.
- Selection: 5-fold cross-validation (`pipeline cv`, folds from seed 0): in each fold the setting with the best mean nDCG@10 on the other four folds scores the held-out fold. The held-out scores are tested against the default: paired randomization test and bootstrap CI. Holm across the two analyzers. The setting chosen in most folds is the one reported. The full-dev table of that setting against the default (`pipeline compare`) is shown too, but it is optimistic, because the same queries chose it.
- Primary metric: nDCG@10. Secondary: recall@100 of the chosen setting (first stage for fusion and reranking), judged@10.
- Expected effect and why: small. BM25 parameters usually move nDCG by a few points, below the E0 MDE of 0.09. Chunks are short (≤ 200 words, table rows ≤ 1,200 characters), so the length normalisation b matters less than on long documents.
- Decision rule: adopt the cross-validated setting only if its Holm-adjusted p < 0.05 and the CI excludes 0; else keep the default (simpler: no tuned constants). The result goes into `current-best.yaml` and `data/configs/kb.yaml` only if adopted.
- Pooling: every grid run is checked for judged@10 ≥ 0.9; below that, its top 10 is pooled and the new pairs are labelled by the same rules (Claude, dev only) before the selection.
- Cost: 32 BM25 runs, seconds each; no download, no LLM call.
- Result (after the run): below.
