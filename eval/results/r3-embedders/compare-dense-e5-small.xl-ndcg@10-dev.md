# r3-embedders: ndcg@10 on dev/xl, baseline dense-e5-small.xl

Baseline mean 0.2712. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| dense-bge-m3.xl | 0.5719 | +0.3006 | [+0.2298, +0.3738] | 0.0001 | 0.0003 | 42/4/4 | 50 | 0.2612 | 0.1034 |
| dense-e5-large-instruct.xl | 0.3197 | +0.0485 | [-0.0072, +0.1057] | 0.1058 | 0.1058 | 26/9/15 | 50 | 0.2078 | 0.0823 |
| dense-qwen3-0.6b.xl | 0.6138 | +0.3426 | [+0.2687, +0.4181] | 0.0001 | 0.0003 | 43/2/5 | 50 | 0.2755 | 0.1091 |
