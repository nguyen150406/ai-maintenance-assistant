# c3-translated-field: ndcg@10 on dev, baseline hybrid-e5-small-k2-n50-l256

Baseline mean 0.5896. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| c3-e5-tr-rr50 | 0.6238 | +0.0342 | [+0.0026, +0.0752] | 0.0600 | 0.0600 | 12/33/5 | 50 | 0.1369 | 0.0542 |

## Δ by language (descriptive, no test)

| language | n | c3-e5-tr-rr50 |
|---|---|---|
| en | 8 | +0.1663 (8) |
| vi+ | 29 | +0.0108 (29) |
| vi- | 13 | +0.0051 (13) |
