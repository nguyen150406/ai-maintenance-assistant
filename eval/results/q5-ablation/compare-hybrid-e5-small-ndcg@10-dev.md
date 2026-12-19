# q5-ablation: ndcg@10 on dev, baseline hybrid-e5-small

Baseline mean 0.4307. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| q2-bigram-fuse | 0.4638 | +0.0331 | [+0.0051, +0.0721] | 0.0311 | 0.0311 | 9/40/1 | 50 | 0.1246 | 0.0493 |
