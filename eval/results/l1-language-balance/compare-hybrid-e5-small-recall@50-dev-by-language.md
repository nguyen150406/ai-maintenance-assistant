# l1-language-balance: recall@50 on dev, baseline hybrid-e5-small

Baseline mean 0.6361. Paired randomization test (10000 sign flips, seed 0); Holm across the 4 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| l1-e5-split | 0.6262 | -0.0099 | [-0.0263, +0.0061] | 0.2550 | 0.5099 | 5/33/12 | 50 | 0.0591 | 0.0234 |
| l1-e5-center | 0.6279 | -0.0082 | [-0.0408, +0.0277] | 0.6581 | 0.6581 | 8/26/16 | 50 | 0.1264 | 0.0500 |
| l1-bge-m3 | 0.6815 | +0.0454 | [-0.0012, +0.0928] | 0.0625 | 0.2500 | 18/24/8 | 50 | 0.1710 | 0.0677 |
| l1-qwen3 | 0.6921 | +0.0560 | [-0.0089, +0.1216] | 0.1041 | 0.3123 | 20/16/14 | 50 | 0.2412 | 0.0955 |

## Δ by language (descriptive, no test)

| language | n | l1-e5-split | l1-e5-center | l1-bge-m3 | l1-qwen3 |
|---|---|---|---|---|---|
| en | 8 | +0.0000 (8) | +0.0899 (8) | +0.1995 (8) | +0.4044 (8) |
| vi+ | 29 | +0.0022 (29) | -0.0114 (29) | +0.0293 (29) | -0.0116 (29) |
| vi- | 13 | -0.0430 (13) | -0.0613 (13) | -0.0136 (13) | -0.0077 (13) |
