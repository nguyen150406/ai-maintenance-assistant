# r2-bm25: 5-fold cross-validation of r2-syllable-fold-stop-k* on dev ndcg@10, baseline r2-syllable-fold-stop-k1.5-b0.75

Folds: random split of the 50 queries (seed 0). Each fold uses the setting with the best mean on the other 4 folds (a tie keeps the baseline). Held-out scores against the baseline: paired randomization test (10000 sign flips), 95% bootstrap CI.

| Fold | Queries | Chosen on the other folds | Held-out mean | Baseline on the fold |
|---|---|---|---|---|
| 1 | 10 | r2-syllable-fold-stop-k0.9-b0.6 | 0.3858 | 0.3698 |
| 2 | 10 | r2-syllable-fold-stop-k0.9-b0.4 | 0.3688 | 0.3590 |
| 3 | 10 | r2-syllable-fold-stop-k0.9-b0.6 | 0.3292 | 0.3151 |
| 4 | 10 | r2-syllable-fold-stop-k0.9-b0.4 | 0.4993 | 0.4873 |
| 5 | 10 | r2-syllable-fold-stop-k0.9-b0.4 | 0.3357 | 0.3018 |

| Cross-validated mean | Baseline mean | Δ | 95% CI | p | W/T/L | n |
|---|---|---|---|---|---|---|
| 0.3837 | 0.3666 | +0.0171 | [-0.0041, +0.0391] | 0.1225 | 24/12/14 | 50 |

Setting chosen most often: r2-syllable-fold-stop-k0.9-b0.4 (3 of 5 folds; mean on all queries 0.3873, baseline 0.3666).
