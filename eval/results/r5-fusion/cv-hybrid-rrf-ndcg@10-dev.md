# r5-fusion: 5-fold cross-validation of hybrid-rrf* on dev ndcg@10, baseline hybrid-rrf60-d100

Folds: random split of the 50 queries (seed 0). Each fold uses the setting with the best mean on the other 4 folds (a tie keeps the baseline). Held-out scores against the baseline: paired randomization test (10000 sign flips), 95% bootstrap CI.

| Fold | Queries | Chosen on the other folds | Held-out mean | Baseline on the fold |
|---|---|---|---|---|
| 1 | 10 | hybrid-rrf30-d100 | 0.4930 | 0.4750 |
| 2 | 10 | hybrid-rrf30-d100 | 0.3895 | 0.3668 |
| 3 | 10 | hybrid-rrf10-d100-k0.9-b0.4 | 0.4338 | 0.4424 |
| 4 | 10 | hybrid-rrf10-d50-k0.9-b0.4 | 0.5251 | 0.5328 |
| 5 | 10 | hybrid-rrf10-d100-k0.9-b0.4 | 0.3743 | 0.4083 |

| Cross-validated mean | Baseline mean | Δ | 95% CI | p | W/T/L | n |
|---|---|---|---|---|---|---|
| 0.4431 | 0.4451 | -0.0019 | [-0.0186, +0.0156] | 0.8267 | 16/14/20 | 50 |

Setting chosen most often: hybrid-rrf10-d100-k0.9-b0.4 (2 of 5 folds; mean on all queries 0.4550, baseline 0.4451).
