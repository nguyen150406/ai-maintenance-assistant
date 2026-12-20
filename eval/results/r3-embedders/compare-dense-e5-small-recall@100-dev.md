# r3-embedders: recall@100 on dev, baseline dense-e5-small

Baseline mean 0.7504. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| dense-bge-m3 | 0.8207 | +0.0703 | [+0.0068, +0.1327] | 0.0355 | 0.1065 | 30/14/6 | 50 | 0.2325 | 0.0921 |
| dense-e5-large-instruct | 0.7481 | -0.0023 | [-0.0543, +0.0512] | 0.9341 | 0.9341 | 12/26/12 | 50 | 0.1941 | 0.0768 |
| dense-qwen3-0.6b | 0.8171 | +0.0667 | [-0.0128, +0.1487] | 0.1079 | 0.2158 | 22/19/9 | 50 | 0.2911 | 0.1153 |
