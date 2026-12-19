# q5-ablation: ndcg@10 on dev/nodiac, baseline hybrid-e5-small.nodiac

Baseline mean 0.3618. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| q2-bigram-fuse.nodiac | 0.4482 | +0.0864 | [+0.0419, +0.1333] | 0.0012 | 0.0012 | 19/4/6 | 29 | 0.1284 | 0.0668 |
