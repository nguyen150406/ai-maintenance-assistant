# a3-crag-lite: recall@10 on dev/xl, baseline k6-haiku-n20.xl

Baseline mean 0.3884. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-q30-haiku.xl | 0.4208 | +0.0324 | [+0.0062, +0.0682] | 0.0188 | 0.0188 | 10/36/4 | 50 | 0.1152 | 0.0456 |
