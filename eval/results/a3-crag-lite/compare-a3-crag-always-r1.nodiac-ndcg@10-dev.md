# a3-crag-lite: ndcg@10 on dev/nodiac, baseline a3-crag-always-r1.nodiac

Baseline mean 0.6052. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-always-r2.nodiac | 0.5567 | -0.0485 | [-0.1107, -0.0075] | 0.0149 | 0.0149 | 0/22/7 | 29 | 0.1514 | 0.0787 |
