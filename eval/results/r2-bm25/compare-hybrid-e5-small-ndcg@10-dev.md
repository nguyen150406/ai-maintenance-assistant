# r2-bm25: ndcg@10 on dev, baseline hybrid-e5-small

Baseline mean 0.4451. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| hybrid-e5-small-k0.9-b0.4 | 0.4397 | -0.0054 | [-0.0228, +0.0121] | 0.5409 | 0.5409 | 17/10/23 | 50 | 0.0634 | 0.0251 |
