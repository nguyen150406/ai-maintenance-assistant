# l1-language-balance: ndcg@10 on dev/xl, baseline hybrid-e5-small.xl

Baseline mean 0.3319. Paired randomization test (10000 sign flips, seed 0); Holm across the 4 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| l1-e5-split.xl | 0.3543 | +0.0223 | [-0.0004, +0.0518] | 0.1002 | 0.1002 | 13/33/4 | 50 | 0.0981 | 0.0388 |
| l1-e5-center.xl | 0.4117 | +0.0797 | [+0.0345, +0.1307] | 0.0012 | 0.0024 | 31/9/10 | 50 | 0.1752 | 0.0694 |
| l1-bge-m3.xl | 0.4243 | +0.0924 | [+0.0504, +0.1369] | 0.0002 | 0.0006 | 32/9/9 | 50 | 0.1585 | 0.0627 |
| l1-qwen3.xl | 0.4941 | +0.1622 | [+0.1100, +0.2176] | 0.0001 | 0.0004 | 37/5/8 | 50 | 0.1961 | 0.0776 |
