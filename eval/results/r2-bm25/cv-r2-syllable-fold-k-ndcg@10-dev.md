# r2-bm25: 5-fold cross-validation of r2-syllable-fold-k* on dev ndcg@10, baseline r2-syllable-fold-k1.5-b0.75

Folds: random split of the 50 queries (seed 0). Each fold uses the setting with the best mean on the other 4 folds (a tie keeps the baseline). Held-out scores against the baseline: paired randomization test (10000 sign flips), 95% bootstrap CI.

| Fold | Queries | Chosen on the other folds | Held-out mean | Baseline on the fold |
|---|---|---|---|---|
| 1 | 10 | r2-syllable-fold-k0.9-b0.4 | 0.3846 | 0.3656 |
| 2 | 10 | r2-syllable-fold-k0.9-b0.4 | 0.3795 | 0.3568 |
| 3 | 10 | r2-syllable-fold-k0.9-b0.4 | 0.3413 | 0.2905 |
| 4 | 10 | r2-syllable-fold-k0.9-b0.4 | 0.5290 | 0.5003 |
| 5 | 10 | r2-syllable-fold-k0.9-b0.4 | 0.3057 | 0.3000 |

| Cross-validated mean | Baseline mean | Δ | 95% CI | p | W/T/L | n |
|---|---|---|---|---|---|---|
| 0.3880 | 0.3626 | +0.0254 | [+0.0044, +0.0464] | 0.0220 | 23/11/16 | 50 |

Setting chosen most often: r2-syllable-fold-k0.9-b0.4 (5 of 5 folds; mean on all queries 0.3880, baseline 0.3626).
