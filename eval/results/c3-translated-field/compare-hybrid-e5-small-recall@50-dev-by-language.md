# c3-translated-field: recall@50 on dev, baseline hybrid-e5-small

Baseline mean 0.6361. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| c3-e5-tr | 0.6621 | +0.0259 | [-0.0022, +0.0570] | 0.0981 | 0.0981 | 13/29/8 | 50 | 0.1098 | 0.0435 |

## Δ by language (descriptive, no test)

| language | n | c3-e5-tr |
|---|---|---|
| en | 8 | +0.1176 (8) |
| vi+ | 29 | +0.0122 (29) |
| vi- | 13 | +0.0001 (13) |
