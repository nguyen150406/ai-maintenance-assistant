# a3-crag-lite: ndcg@10 on dev, baseline a3-crag-always-r1

Baseline mean 0.6101. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-always-r2 | 0.6081 | -0.0020 | [-0.0123, +0.0082] | 0.7353 | 0.7353 | 2/41/7 | 50 | 0.0372 | 0.0147 |
