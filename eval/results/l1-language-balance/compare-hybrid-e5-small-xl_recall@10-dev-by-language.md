# l1-language-balance: xl_recall@10 on dev, baseline hybrid-e5-small

Baseline mean 0.0134. Paired randomization test (10000 sign flips, seed 0); Holm across the 4 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| l1-e5-split | 0.0342 | +0.0208 | [+0.0000, +0.0521] | 0.4968 | 1.0000 | 2/30/0 | 32 | 0.0820 | 0.0406 |
| l1-e5-center | 0.0327 | +0.0193 | [+0.0000, +0.0491] | 0.4967 | 1.0000 | 2/30/0 | 32 | 0.0764 | 0.0378 |
| l1-bge-m3 | 0.0269 | +0.0135 | [+0.0000, +0.0375] | 0.4964 | 1.0000 | 2/30/0 | 32 | 0.0610 | 0.0302 |
| l1-qwen3 | 0.0314 | +0.0180 | [+0.0000, +0.0433] | 0.2491 | 0.9963 | 3/29/0 | 32 | 0.0650 | 0.0322 |

## Δ by language (descriptive, no test)

| language | n | l1-e5-split | l1-e5-center | l1-bge-m3 | l1-qwen3 |
|---|---|---|---|---|---|
| en | 8 | +0.0417 (8) | +0.0774 (8) | +0.0542 (8) | +0.0720 (8) |
| vi+ | 29 | +0.0000 (19) | +0.0000 (19) | +0.0000 (19) | +0.0000 (19) |
| vi- | 13 | +0.0667 (5) | +0.0000 (5) | +0.0000 (5) | +0.0000 (5) |
