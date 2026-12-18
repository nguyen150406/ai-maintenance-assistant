# c3-translated-field: xl_recall@50 on dev, baseline hybrid-e5-small

Baseline mean 0.0713. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| c3-e5-tr | 0.1429 | +0.0716 | [+0.0228, +0.1283] | 0.0111 | 0.0111 | 9/22/1 | 32 | 0.1563 | 0.0774 |

## Δ by language (descriptive, no test)

| language | n | c3-e5-tr |
|---|---|---|
| en | 8 | +0.1332 (8) |
| vi+ | 29 | +0.0674 (19) |
| vi- | 13 | -0.0111 (5) |
