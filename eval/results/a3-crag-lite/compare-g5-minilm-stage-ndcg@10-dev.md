# a3-crag-lite: ndcg@10 on dev, baseline g5-minilm-stage

Baseline mean 0.5991. Paired randomization test (10000 sign flips, seed 0); Holm across the 2 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-always-r1 | 0.6101 | +0.0111 | [-0.0098, +0.0339] | 0.3374 | 0.6747 | 14/24/12 | 50 | 0.0801 | 0.0317 |
| a3-crag-always-r2 | 0.6081 | +0.0091 | [-0.0145, +0.0344] | 0.4741 | 0.6747 | 13/26/11 | 50 | 0.0883 | 0.0350 |
