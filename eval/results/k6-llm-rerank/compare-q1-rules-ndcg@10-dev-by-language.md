# k6-llm-rerank: ndcg@10 on dev, baseline q1-rules

Baseline mean 0.6805. Paired randomization test (10000 sign flips, seed 0); Holm across the 4 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| k6-bge-haiku-n10 | 0.7281 | +0.0476 | [+0.0310, +0.0666] | 0.0001 | 0.0004 | 33/14/3 | 50 | 0.0642 | 0.0254 |
| k6-bge-haiku-n10-nothink | 0.7103 | +0.0298 | [+0.0123, +0.0489] | 0.0015 | 0.0030 | 29/11/10 | 50 | 0.0666 | 0.0264 |
| k6-haiku-n20 | 0.7737 | +0.0932 | [+0.0571, +0.1339] | 0.0001 | 0.0004 | 37/8/5 | 50 | 0.1375 | 0.0544 |
| k6-haiku-n20-nothink | 0.7249 | +0.0444 | [+0.0065, +0.0835] | 0.0265 | 0.0265 | 29/8/13 | 50 | 0.1404 | 0.0556 |

## Δ by language (descriptive, no test)

| language | n | k6-bge-haiku-n10 | k6-bge-haiku-n10-nothink | k6-haiku-n20 | k6-haiku-n20-nothink |
|---|---|---|---|---|---|
| en | 8 | +0.0427 (8) | +0.0186 (8) | +0.0540 (8) | -0.0015 (8) |
| vi+ | 29 | +0.0452 (29) | +0.0315 (29) | +0.0847 (29) | +0.0467 (29) |
| vi- | 13 | +0.0561 (13) | +0.0330 (13) | +0.1364 (13) | +0.0676 (13) |
