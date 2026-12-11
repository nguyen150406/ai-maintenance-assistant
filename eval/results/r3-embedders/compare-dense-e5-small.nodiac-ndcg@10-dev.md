# r3-embedders: ndcg@10 on dev/nodiac, baseline dense-e5-small.nodiac

Baseline mean 0.2322. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| dense-bge-m3.nodiac | 0.2280 | -0.0042 | [-0.0622, +0.0524] | 0.8948 | 1.0000 | 9/14/6 | 29 | 0.1618 | 0.0841 |
| dense-e5-large-instruct.nodiac | 0.2204 | -0.0117 | [-0.0744, +0.0560] | 0.7323 | 1.0000 | 9/10/10 | 29 | 0.1846 | 0.0960 |
| dense-qwen3-0.6b.nodiac | 0.2305 | -0.0017 | [-0.0815, +0.0730] | 0.9657 | 1.0000 | 12/10/7 | 29 | 0.2189 | 0.1138 |
