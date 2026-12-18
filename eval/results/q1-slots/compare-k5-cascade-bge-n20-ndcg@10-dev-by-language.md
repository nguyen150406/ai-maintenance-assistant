# q1-slots: ndcg@10 on dev, baseline k5-cascade-bge-n20

Baseline mean 0.6335. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| q1-gold-slots | 0.6811 | +0.0476 | [+0.0130, +0.0898] | 0.0062 | 0.0124 | 13/33/4 | 50 | 0.1414 | 0.0560 |
| q1-rules | 0.6811 | +0.0476 | [+0.0130, +0.0898] | 0.0062 | 0.0124 | 13/33/4 | 50 | 0.1414 | 0.0560 |
| s1-official | 0.2937 | -0.3398 | [-0.4299, -0.2470] | 0.0001 | 0.0003 | 7/1/42 | 50 | 0.3410 | 0.1350 |

## Δ by language (descriptive, no test)

| language | n | q1-gold-slots | q1-rules | s1-official |
|---|---|---|---|---|
| en | 8 | +0.2061 (8) | +0.2061 (8) | -0.0925 (8) |
| vi+ | 29 | +0.0040 (29) | +0.0040 (29) | -0.4251 (29) |
| vi- | 13 | +0.0472 (13) | +0.0472 (13) | -0.3017 (13) |
