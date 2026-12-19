# q5-ablation: ndcg@10 on dev/nodiac, baseline k6-haiku-n20.nodiac

Baseline mean 0.7401. Paired randomization test (10000 sign flips, seed 0); Holm across the 2 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| q5-haiku-no-restore.nodiac | 0.6213 | -0.1188 | [-0.1843, -0.0600] | 0.0006 | 0.0012 | 5/5/19 | 29 | 0.1732 | 0.0901 |
| q5-haiku-no-filters.nodiac | 0.7198 | -0.0203 | [-0.0591, +0.0119] | 0.3191 | 0.3191 | 7/12/10 | 29 | 0.0992 | 0.0516 |
