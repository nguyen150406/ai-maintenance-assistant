# a3-crag-lite: recall@10 on dev, baseline g5-minilm-stage

Baseline mean 0.3677. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-always-r1 | 0.3716 | +0.0039 | [-0.0188, +0.0261] | 0.7525 | 0.7525 | 9/33/8 | 50 | 0.0819 | 0.0324 |
