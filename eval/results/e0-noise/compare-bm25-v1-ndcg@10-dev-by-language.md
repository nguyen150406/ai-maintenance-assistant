# e0-noise: ndcg@10 on dev, baseline bm25-v1

Baseline mean 0.3378. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| bm25-syllable-fold | 0.3626 | +0.0249 | [-0.0371, +0.0823] | 0.4414 | 0.4414 | 23/9/18 | 50 | 0.2216 | 0.0878 |
| dense-e5-small | 0.4193 | +0.0816 | [+0.0179, +0.1433] | 0.0099 | 0.0198 | 34/3/13 | 50 | 0.2255 | 0.0893 |
| hybrid-e5-small | 0.4451 | +0.1073 | [+0.0406, +0.1761] | 0.0022 | 0.0066 | 32/6/12 | 50 | 0.2449 | 0.0970 |

## Δ by language (descriptive, no test)

| language | n | bm25-syllable-fold | dense-e5-small | hybrid-e5-small |
|---|---|---|---|---|
| en | 8 | -0.0058 (8) | +0.0824 (8) | +0.0609 (8) |
| vi+ | 29 | -0.0525 (29) | +0.0511 (29) | +0.0374 (29) |
| vi- | 13 | +0.2164 (13) | +0.1491 (13) | +0.2918 (13) |
