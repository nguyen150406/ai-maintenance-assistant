# l1-language-balance: xl_recall@50 on dev, baseline hybrid-e5-small

Baseline mean 0.0713. Paired randomization test (10000 sign flips, seed 0); Holm across the 4 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| l1-e5-split | 0.1391 | +0.0678 | [+0.0172, +0.1428] | 0.0172 | 0.0344 | 7/25/0 | 32 | 0.1892 | 0.0937 |
| l1-e5-center | 0.1085 | +0.0372 | [+0.0028, +0.0844] | 0.1253 | 0.1253 | 4/28/0 | 32 | 0.1236 | 0.0612 |
| l1-bge-m3 | 0.2357 | +0.1644 | [+0.0873, +0.2526] | 0.0004 | 0.0012 | 13/19/0 | 32 | 0.2447 | 0.1211 |
| l1-qwen3 | 0.2547 | +0.1834 | [+0.0924, +0.2845] | 0.0001 | 0.0004 | 13/19/0 | 32 | 0.2850 | 0.1411 |

## Δ by language (descriptive, no test)

| language | n | l1-e5-split | l1-e5-center | l1-bge-m3 | l1-qwen3 |
|---|---|---|---|---|---|
| en | 8 | +0.0125 (8) | +0.1489 (8) | +0.2868 (8) | +0.5062 (8) |
| vi+ | 29 | +0.0826 (19) | +0.0000 (19) | +0.1386 (19) | +0.0870 (19) |
| vi- | 13 | +0.1000 (5) | +0.0000 (5) | +0.0667 (5) | +0.0333 (5) |
