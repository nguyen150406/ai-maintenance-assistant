# a3-crag-lite: ndcg@10 on dev/xl, baseline g5-minilm-stage.xl

Baseline mean 0.5503. Paired randomization test (10000 sign flips, seed 0); Holm across the 2 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-always-r1.xl | 0.5975 | +0.0472 | [+0.0079, +0.0908] | 0.0314 | 0.0314 | 19/14/17 | 50 | 0.1519 | 0.0602 |
| a3-crag-always-r2.xl | 0.6091 | +0.0588 | [+0.0180, +0.1033] | 0.0091 | 0.0182 | 22/14/14 | 50 | 0.1572 | 0.0623 |
