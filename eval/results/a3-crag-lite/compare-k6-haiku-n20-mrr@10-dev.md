# a3-crag-lite: mrr@10 on dev, baseline k6-haiku-n20

Baseline mean 0.9451. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-q30-haiku | 0.9222 | -0.0229 | [-0.0657, +0.0000] | 0.4988 | 0.4988 | 0/48/2 | 50 | 0.1424 | 0.0564 |
