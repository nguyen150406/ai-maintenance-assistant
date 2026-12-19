# a3-crag-lite: mrr@10 on dev/xl, baseline k6-haiku-n20.xl

Baseline mean 0.8845. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-q30-haiku.xl | 0.9000 | +0.0155 | [-0.0129, +0.0538] | 0.4979 | 0.4979 | 2/46/2 | 50 | 0.1250 | 0.0495 |
