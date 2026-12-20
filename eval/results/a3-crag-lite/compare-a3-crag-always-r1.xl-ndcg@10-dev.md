# a3-crag-lite: ndcg@10 on dev/xl, baseline a3-crag-always-r1.xl

Baseline mean 0.5975. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-always-r2.xl | 0.6091 | +0.0116 | [-0.0048, +0.0292] | 0.1949 | 0.1949 | 13/30/7 | 50 | 0.0622 | 0.0246 |
