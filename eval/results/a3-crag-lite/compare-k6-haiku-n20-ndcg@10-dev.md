# a3-crag-lite: ndcg@10 on dev, baseline k6-haiku-n20

Baseline mean 0.7737. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-q30-haiku | 0.7631 | -0.0107 | [-0.0542, +0.0205] | 0.7201 | 0.7201 | 5/39/6 | 50 | 0.1371 | 0.0543 |
