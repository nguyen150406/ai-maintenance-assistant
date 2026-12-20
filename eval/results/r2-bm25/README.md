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

## Result (dev, 50 queries, harness commit e8c97bf, not dirty)

On the final qrels R1 gives `syllable+fold+stop` 0.367 and `syllable+fold` 0.363: the same two analyzers (the numbers in the Analyzers line above came from the qrels before the pool extension). All 32 grid runs have judged@10 = 1.00; their top 10 were pooled and labelled before this scoring.

Cross-validated selection (5 folds, seed 0; per-fold tables in `cv-r2-syllable-fold-k-ndcg@10-dev.md` and `cv-r2-syllable-fold-stop-k-ndcg@10-dev.md`), Holm across the two analyzers:

| Analyzer | Setting chosen (folds) | CV mean | Default | Δ | 95% CI | p | p (Holm) | W/T/L |
|---|---|---|---|---|---|---|---|---|
| `syllable+fold` | k1 0.9, b 0.4 (5 of 5) | 0.388 | 0.363 | +0.025 | [+0.004, +0.046] | 0.022 | **0.044** | 23/11/16 |
| `syllable+fold+stop` | k1 0.9, b 0.4 (3 of 5; b 0.6 in 2) | 0.384 | 0.367 | +0.017 | [−0.004, +0.039] | 0.122 | 0.122 | 24/12/14 |

nDCG@10 over the grid (rows k1, columns b; default in bold):

| `syllable+fold` | 0.4 | 0.6 | 0.75 | 0.9 | | `syllable+fold+stop` | 0.4 | 0.6 | 0.75 | 0.9 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 0.388 | 0.380 | 0.367 | 0.361 | | 0.9 | 0.387 | 0.387 | 0.377 | 0.373 |
| 1.2 | 0.385 | 0.377 | 0.371 | 0.357 | | 1.2 | 0.382 | 0.375 | 0.368 | 0.365 |
| 1.5 | 0.381 | 0.368 | **0.363** | 0.355 | | 1.5 | 0.371 | 0.376 | **0.367** | 0.354 |
| 2.0 | 0.376 | 0.363 | 0.356 | 0.338 | | 2.0 | 0.373 | 0.368 | 0.360 | 0.350 |

**Findings.**
- Lower k1 and lower b help almost everywhere in the grid, and the best setting is its corner (k1 0.9, b 0.4). Values below the grid were not tried and are not added after seeing the numbers.
- `syllable+fold` with k1 0.9, b 0.4 passes the rule: +0.025 nDCG@10, Holm 0.044, CI above 0. Every fold chose it, so its CV mean equals its full-dev mean (0.388). The gain is below the E0 MDE of 0.09 but detectable, because two BM25 settings rank most queries alike (SD of Δ 0.076, against 0.22 between different systems). It is spread over the languages: +0.02 `en`, +0.02 `vi+`, +0.03 `vi-` (descriptive).
- recall@100 does not move: 0.721 against 0.729 (Δ −0.008, p 0.64); over the grid it stays within 0.71–0.74.
- `syllable+fold+stop` does not pass (Holm 0.12).
- Robustness, checked after the result and not registered: with fold seeds 0–19 the setting chosen most often is always k1 0.9, b 0.4, but the held-out gain of `syllable+fold` ranges from +0.013 to +0.025 and the rule is met for 9 of the 20 seeds. The pass at the registered seed 0 is borderline. Later cards that use `pipeline cv` should repeat it over several seeds.
- Check added after the result, descriptive and not registered: `current-best` with the tuned BM25 (`hybrid-e5-small-k0.9-b0.4`) scores 0.440 against 0.445 for `hybrid-e5-small` (Δ −0.005, 95% CI [−0.023, +0.012]); recall@100 0.813 against 0.814. The BM25 gain does not carry into the fusion. Tables: `compare-hybrid-e5-small-*.md`.

**Decision.**
- BM25 on its own: `syllable+fold` with k1 = 0.9 and b = 0.4 passes the registered rule, but only borderline (seed check above). It is recorded as weak evidence that lower k1 and b suit this KB, not as a finding.
- `current-best.yaml` does not change. Inside the hybrid the tuned constants make no measurable difference, so the default (no tuned constants) stays. R5 tests both lexical settings inside the fusion.
- `data/configs/kb.yaml` does not change yet. Any change there gives a new index version, and its lexical block still says `v1`. It is updated once, analyzer and k1/b together, when R5 fixes the lexical branch.

## Reference: TF-IDF (`tfidf-syllable-fold`, harness commit e8c97bf)

The classic reference of RQ1, not a candidate. Same analyzer as the BM25 default, against `r2-syllable-fold-k1.5-b0.75`:
- **nDCG@10:** 0.301 against 0.363. Δ −0.062, 95% CI [−0.093, −0.030], p 0.0004, W/T/L 10/9/31.
- **recall@100:** 0.696 against 0.729 (Δ −0.033, p 0.004).
- **By language:** the loss is on Vietnamese queries (−0.06 `vi+`, −0.10 `vi-`); English is even (−0.001).
- **judged@10:** 1.00.

This TF-IDF dampens term frequency only by a log (sublinear tf) and scores by cosine, so each section vector is normalised to unit length. It has no tunable saturation (k1) or length normalisation (b) as BM25 does, and in a short section a repeated symptom word dominates the vector, so short sections that repeat a symptom word outrank the right device. For `q-dev-048` (air conditioner smells of burning wire), TF-IDF puts two refrigerator bad-smell card sections first, while BM25 puts the air-conditioner burning-smell card first.

Tables: `compare-r2-syllable-fold-k1.5-b0.75-*-dev*.md`.
