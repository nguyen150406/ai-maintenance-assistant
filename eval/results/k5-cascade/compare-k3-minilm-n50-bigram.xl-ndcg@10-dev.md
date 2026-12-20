# k5-cascade: ndcg@10 on dev/xl, baseline k3-minilm-n50-bigram.xl

Baseline mean 0.5219. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| k5-cascade-bge-n5.xl | 0.5308 | +0.0089 | [+0.0027, +0.0154] | 0.0066 | 0.0066 | 19/25/6 | 50 | 0.0233 | 0.0092 |
| k5-cascade-bge-n10.xl | 0.5435 | +0.0215 | [+0.0124, +0.0317] | 0.0001 | 0.0003 | 30/15/5 | 50 | 0.0352 | 0.0139 |
| k5-cascade-bge-n20.xl | 0.5625 | +0.0406 | [+0.0158, +0.0666] | 0.0015 | 0.0030 | 29/13/8 | 50 | 0.0928 | 0.0368 |
