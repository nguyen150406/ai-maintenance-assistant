# r3-embedders: ndcg@10 on dev, baseline dense-e5-small

Baseline mean 0.4213. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| dense-bge-m3 | 0.4908 | +0.0695 | [-0.0032, +0.1480] | 0.0777 | 0.2220 | 25/3/22 | 50 | 0.2751 | 0.1089 |
| dense-e5-large-instruct | 0.4845 | +0.0632 | [-0.0054, +0.1304] | 0.0740 | 0.2220 | 31/3/16 | 50 | 0.2462 | 0.0975 |
| dense-qwen3-0.6b | 0.4857 | +0.0643 | [-0.0158, +0.1473] | 0.1297 | 0.2220 | 27/1/22 | 50 | 0.2992 | 0.1185 |

## Δ by language (descriptive, no test)

| language | n | dense-bge-m3 | dense-e5-large-instruct | dense-qwen3-0.6b |
|---|---|---|---|---|
| en | 8 | +0.2648 (8) | +0.0760 (8) | +0.3191 (8) |
| vi+ | 29 | +0.0964 (29) | +0.1254 (29) | +0.0004 (29) |
| vi- | 13 | -0.1107 (13) | -0.0835 (13) | +0.0502 (13) |
