# q3-crosslingual: ndcg@10 on dev, baseline hybrid-e5-small

Baseline mean 0.4451. Paired randomization test (10000 sign flips, seed 0); Holm across the 2 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| q3-langfusion-drop | 0.4435 | -0.0016 | [-0.0139, +0.0091] | 1.0000 | 1.0000 | 1/48/1 | 50 | 0.0394 | 0.0156 |
| q3-langfusion-tokens | 0.4435 | -0.0016 | [-0.0139, +0.0091] | 1.0000 | 1.0000 | 1/48/1 | 50 | 0.0394 | 0.0156 |

## Δ by language (descriptive, no test)

| language | n | q3-langfusion-drop | q3-langfusion-tokens |
|---|---|---|---|
| en | 8 | -0.0289 (8) | -0.0289 (8) |
| vi+ | 29 | +0.0000 (29) | +0.0000 (29) |
| vi- | 13 | +0.0116 (13) | +0.0116 (13) |
