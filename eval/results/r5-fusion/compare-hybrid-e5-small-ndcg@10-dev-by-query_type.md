# r5-fusion: ndcg@10 on dev, baseline hybrid-e5-small

Baseline mean 0.4451. Paired randomization test (10000 sign flips, seed 0); Holm across the 2 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| hybrid-rrf10-d100-k0.9-b0.4 | 0.4550 | +0.0099 | [-0.0111, +0.0321] | 0.3702 | 0.7403 | 25/6/19 | 50 | 0.0779 | 0.0308 |
| hybrid-cc-a0.4-k0.9-b0.4 | 0.4540 | +0.0090 | [-0.0176, +0.0347] | 0.5133 | 0.7403 | 24/5/21 | 50 | 0.0957 | 0.0379 |

## Δ by query_type (descriptive, no test)

| query_type | n | hybrid-rrf10-d100-k0.9-b0.4 | hybrid-cc-a0.4-k0.9-b0.4 |
|---|---|---|---|
| ambiguous | 4 | +0.0917 (4) | +0.0256 (4) |
| error_code | 8 | +0.0481 (8) | +0.0049 (8) |
| how_to | 5 | -0.0222 (5) | -0.0092 (5) |
| model_specific | 3 | +0.0109 (3) | +0.0501 (3) |
| symptom | 30 | -0.0059 (30) | +0.0068 (30) |
