# q5-ablation: ndcg@10 on dev/nodiac, baseline q2-bigram-fuse.nodiac

Baseline mean 0.4482. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| q5-hybrid-restore-filters.nodiac | 0.4681 | +0.0199 | [-0.0108, +0.0509] | 0.2290 | 0.2290 | 12/11/6 | 29 | 0.0863 | 0.0449 |
