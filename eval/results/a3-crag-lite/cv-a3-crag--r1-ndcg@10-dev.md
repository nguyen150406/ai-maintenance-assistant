# a3-crag-lite: 5-fold cross-validation of a3-crag-*-r1 on dev ndcg@10, baseline g5-minilm-stage

Folds: random split of the 50 queries (seed 0). Each fold uses the setting with the best mean on the other 4 folds (a tie keeps the baseline). Held-out scores against the baseline: paired randomization test (10000 sign flips), 95% bootstrap CI.

| Fold | Queries | Chosen on the other folds | Held-out mean | Baseline on the fold |
|---|---|---|---|---|
| 1 | 10 | a3-crag-q30-r1 | 0.7065 | 0.7081 |
| 2 | 10 | a3-crag-q90-r1 | 0.4367 | 0.4692 |
| 3 | 10 | a3-crag-q10-r1 | 0.6082 | 0.5960 |
| 4 | 10 | a3-crag-q30-r1 | 0.6256 | 0.6092 |
| 5 | 10 | a3-crag-q90-r1 | 0.5947 | 0.6129 |

| Cross-validated mean | Baseline mean | Δ | 95% CI | p | W/T/L | n |
|---|---|---|---|---|---|---|
| 0.5943 | 0.5991 | -0.0047 | [-0.0171, +0.0073] | 0.4576 | 6/36/8 | 50 |

Setting chosen most often: a3-crag-q30-r1 (2 of 5 folds; mean on all queries 0.6148, baseline 0.5991).
