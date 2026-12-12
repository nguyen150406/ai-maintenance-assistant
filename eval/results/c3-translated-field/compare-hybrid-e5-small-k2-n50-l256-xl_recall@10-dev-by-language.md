# c3-translated-field: xl_recall@10 on dev, baseline hybrid-e5-small-k2-n50-l256

Baseline mean 0.0408. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| c3-e5-tr-rr50 | 0.0826 | +0.0418 | [+0.0062, +0.0874] | 0.0598 | 0.0598 | 5/27/0 | 32 | 0.1174 | 0.0581 |

## Δ by language (descriptive, no test)

| language | n | c3-e5-tr-rr50 |
|---|---|---|
| en | 8 | +0.1332 (8) |
| vi+ | 29 | +0.0144 (19) |
| vi- | 13 | +0.0000 (5) |
