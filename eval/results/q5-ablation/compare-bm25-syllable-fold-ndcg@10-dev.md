# q5-ablation: ndcg@10 on dev, baseline bm25-syllable-fold

Baseline mean 0.3519. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| hybrid-e5-small | 0.4307 | +0.0787 | [+0.0378, +0.1177] | 0.0003 | 0.0003 | 37/6/7 | 50 | 0.1438 | 0.0570 |
