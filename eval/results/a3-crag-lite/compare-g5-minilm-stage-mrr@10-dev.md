# a3-crag-lite: mrr@10 on dev, baseline g5-minilm-stage

Baseline mean 0.8333. Paired randomization test (10000 sign flips, seed 0); Holm across the 2 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-always-r1 | 0.8200 | -0.0133 | [-0.0367, +0.0000] | 0.5130 | 1.0000 | 0/48/2 | 50 | 0.0741 | 0.0293 |
| a3-crag-always-r2 | 0.8200 | -0.0133 | [-0.0367, +0.0000] | 0.5130 | 1.0000 | 0/48/2 | 50 | 0.0741 | 0.0293 |
