# q5-ablation: ndcg@10 on dev, baseline dense-e5-small

Baseline mean 0.4064. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| hybrid-e5-small | 0.4307 | +0.0242 | [-0.0278, +0.0761] | 0.3821 | 0.3821 | 25/2/23 | 50 | 0.1923 | 0.0761 |
