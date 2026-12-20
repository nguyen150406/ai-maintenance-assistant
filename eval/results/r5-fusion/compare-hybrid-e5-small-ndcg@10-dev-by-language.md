# r5-fusion: ndcg@10 on dev, baseline hybrid-e5-small

Baseline mean 0.4451. Paired randomization test (10000 sign flips, seed 0); Holm across the 2 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| hybrid-rrf10-d100-k0.9-b0.4 | 0.4550 | +0.0099 | [-0.0111, +0.0321] | 0.3702 | 0.7403 | 25/6/19 | 50 | 0.0779 | 0.0308 |
| hybrid-cc-a0.4-k0.9-b0.4 | 0.4540 | +0.0090 | [-0.0176, +0.0347] | 0.5133 | 0.7403 | 24/5/21 | 50 | 0.0957 | 0.0379 |

## Δ by language (descriptive, no test)

| language | n | hybrid-rrf10-d100-k0.9-b0.4 | hybrid-cc-a0.4-k0.9-b0.4 |
|---|---|---|---|
| en | 8 | +0.0054 (8) | +0.0202 (8) |
| vi+ | 29 | +0.0054 (29) | +0.0171 (29) |
| vi- | 13 | +0.0228 (13) | -0.0160 (13) |
