# r6-adaptive-fusion: ndcg@10 on dev, baseline hybrid-e5-small

Baseline mean 0.4451. Paired randomization test (10000 sign flips, seed 0); Holm across the 4 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| hybrid-adaptive-w2 | 0.4422 | -0.0029 | [-0.0140, +0.0079] | 0.6011 | 0.8207 | 2/42/6 | 50 | 0.0393 | 0.0156 |
| hybrid-adaptive-w3 | 0.4397 | -0.0054 | [-0.0178, +0.0068] | 0.4104 | 0.8207 | 2/42/6 | 50 | 0.0445 | 0.0176 |
| hybrid-exact | 0.4706 | +0.0255 | [+0.0036, +0.0537] | 0.0585 | 0.1755 | 6/42/2 | 50 | 0.0918 | 0.0364 |
| hybrid-exact-pin | 0.4741 | +0.0290 | [+0.0044, +0.0589] | 0.0384 | 0.1536 | 7/41/2 | 50 | 0.1000 | 0.0396 |

## Δ by query_type (descriptive, no test)

| query_type | n | hybrid-adaptive-w2 | hybrid-adaptive-w3 | hybrid-exact | hybrid-exact-pin |
|---|---|---|---|---|---|
| ambiguous | 4 | +0.0000 (4) | +0.0000 (4) | +0.1259 (4) | +0.1259 (4) |
| error_code | 8 | +0.0063 (8) | -0.0057 (8) | +0.1084 (8) | +0.1417 (8) |
| how_to | 5 | +0.0000 (5) | +0.0000 (5) | +0.0000 (5) | +0.0000 (5) |
| model_specific | 3 | -0.0644 (3) | -0.0742 (3) | -0.0322 (3) | -0.0622 (3) |
| symptom | 30 | +0.0000 (30) | +0.0000 (30) | +0.0000 (30) | +0.0000 (30) |
