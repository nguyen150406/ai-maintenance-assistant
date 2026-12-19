# a3-crag-lite: ndcg@10 on dev/xl, baseline k6-haiku-n20.xl

Baseline mean 0.6624. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-q30-haiku.xl | 0.7235 | +0.0611 | [+0.0260, +0.1029] | 0.0013 | 0.0013 | 14/33/3 | 50 | 0.1423 | 0.0564 |
