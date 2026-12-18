# c3-translated-field: xl_recall@10 on dev, baseline hybrid-e5-small

Baseline mean 0.0134. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| c3-e5-tr | 0.0179 | +0.0045 | [+0.0000, +0.0134] | 1.0000 | 1.0000 | 1/31/0 | 32 | 0.0253 | 0.0125 |

## Δ by language (descriptive, no test)

| language | n | c3-e5-tr |
|---|---|---|
| en | 8 | +0.0179 (8) |
| vi+ | 29 | +0.0000 (19) |
| vi- | 13 | +0.0000 (5) |
