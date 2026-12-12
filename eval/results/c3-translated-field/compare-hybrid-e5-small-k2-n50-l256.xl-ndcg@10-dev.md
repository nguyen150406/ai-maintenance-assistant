# c3-translated-field: ndcg@10 on dev/xl, baseline hybrid-e5-small-k2-n50-l256.xl

Baseline mean 0.5663. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| c3-e5-tr-rr50.xl | 0.6264 | +0.0601 | [+0.0236, +0.1045] | 0.0005 | 0.0005 | 19/25/6 | 50 | 0.1500 | 0.0594 |
