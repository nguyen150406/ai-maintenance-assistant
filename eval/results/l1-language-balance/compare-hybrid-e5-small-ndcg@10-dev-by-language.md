# l1-language-balance: ndcg@10 on dev, baseline hybrid-e5-small

Baseline mean 0.4379. Paired randomization test (10000 sign flips, seed 0); Holm across the 4 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| l1-e5-split | 0.4424 | +0.0045 | [-0.0012, +0.0129] | 0.4383 | 1.0000 | 3/45/2 | 50 | 0.0264 | 0.0105 |
| l1-e5-center | 0.4118 | -0.0261 | [-0.0682, +0.0136] | 0.2268 | 0.9071 | 18/7/25 | 50 | 0.1468 | 0.0581 |
| l1-bge-m3 | 0.4352 | -0.0026 | [-0.0480, +0.0426] | 0.9106 | 1.0000 | 23/6/21 | 50 | 0.1634 | 0.0647 |
| l1-qwen3 | 0.4186 | -0.0192 | [-0.0710, +0.0321] | 0.4802 | 1.0000 | 18/4/28 | 50 | 0.1879 | 0.0744 |

## Δ by language (descriptive, no test)

| language | n | l1-e5-split | l1-e5-center | l1-bge-m3 | l1-qwen3 |
|---|---|---|---|---|---|
| en | 8 | +0.0192 (8) | +0.0870 (8) | +0.0459 (8) | +0.1103 (8) |
| vi+ | 29 | +0.0000 (29) | -0.0175 (29) | +0.0248 (29) | -0.0173 (29) |
| vi- | 13 | +0.0054 (13) | -0.1150 (13) | -0.0937 (13) | -0.1032 (13) |
