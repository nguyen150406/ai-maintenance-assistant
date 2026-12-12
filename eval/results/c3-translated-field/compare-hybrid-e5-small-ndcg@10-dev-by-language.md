# c3-translated-field: ndcg@10 on dev, baseline hybrid-e5-small

Baseline mean 0.4379. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| c3-e5-tr | 0.4285 | -0.0094 | [-0.0279, +0.0081] | 0.3159 | 0.3159 | 14/17/19 | 50 | 0.0651 | 0.0258 |

## Δ by language (descriptive, no test)

| language | n | c3-e5-tr |
|---|---|---|
| en | 8 | -0.0094 (8) |
| vi+ | 29 | -0.0160 (29) |
| vi- | 13 | +0.0054 (13) |
