# r5-fusion: 5-fold cross-validation of hybrid-cc-* on dev ndcg@10, baseline hybrid-rrf60-d100

Folds: random split of the 50 queries (seed 0). Each fold uses the setting with the best mean on the other 4 folds (a tie keeps the baseline). Held-out scores against the baseline: paired randomization test (10000 sign flips), 95% bootstrap CI.

| Fold | Queries | Chosen on the other folds | Held-out mean | Baseline on the fold |
|---|---|---|---|---|
| 1 | 10 | hybrid-cc-a0.5-k0.9-b0.4 | 0.4942 | 0.4750 |
| 2 | 10 | hybrid-cc-a0.4-k0.9-b0.4 | 0.4093 | 0.3668 |
| 3 | 10 | hybrid-cc-a0.4-k0.9-b0.4 | 0.4343 | 0.4424 |
| 4 | 10 | hybrid-cc-a0.3-k0.9-b0.4 | 0.4508 | 0.5328 |
| 5 | 10 | hybrid-cc-a0.4-k0.9-b0.4 | 0.3880 | 0.4083 |

| Cross-validated mean | Baseline mean | Δ | 95% CI | p | W/T/L | n |
|---|---|---|---|---|---|---|
| 0.4353 | 0.4451 | -0.0097 | [-0.0360, +0.0159] | 0.4749 | 21/4/25 | 50 |

Setting chosen most often: hybrid-cc-a0.4-k0.9-b0.4 (3 of 5 folds; mean on all queries 0.4540, baseline 0.4451).
