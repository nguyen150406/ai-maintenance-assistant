# course-metrics: f1@10 on dev, baseline bm25-syllable-fold

Baseline mean 0.2280. Paired randomization test (10000 sign flips, seed 0); Holm across the 4 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| bm25-v1 | 0.2026 | -0.0254 | [-0.0621, +0.0121] | 0.2011 | 0.5747 | 12/20/18 | 50 | 0.1371 | 0.0543 |
| bm25-syllable | 0.1996 | -0.0285 | [-0.0642, +0.0091] | 0.1437 | 0.5747 | 11/21/18 | 50 | 0.1347 | 0.0533 |
| bm25-word | 0.2023 | -0.0257 | [-0.0644, +0.0143] | 0.2069 | 0.5747 | 10/22/18 | 50 | 0.1415 | 0.0560 |
| bm25-word-fold | 0.2113 | -0.0167 | [-0.0408, +0.0058] | 0.1667 | 0.5747 | 8/29/13 | 50 | 0.0841 | 0.0333 |
