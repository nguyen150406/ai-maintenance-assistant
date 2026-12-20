# q5-ablation: ndcg@10 on dev, baseline q2-bigram-fuse

Baseline mean 0.4638. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| q5-hybrid-restore-filters | 0.5015 | +0.0378 | [+0.0116, +0.0698] | 0.0056 | 0.0056 | 16/25/9 | 50 | 0.1055 | 0.0418 |
