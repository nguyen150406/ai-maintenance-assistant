# k4-combined: ndcg@10 on dev, baseline k3-minilm-n50-bigram

Baseline mean 0.5513. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| k4-minilm-n20-bigram | 0.5131 | -0.0382 | [-0.0697, -0.0088] | 0.0189 | 0.0567 | 13/14/23 | 50 | 0.1125 | 0.0446 |
| k4-m3-minilm-n50-bigram | 0.5712 | +0.0199 | [-0.0203, +0.0671] | 0.4084 | 0.8167 | 12/22/16 | 50 | 0.1604 | 0.0635 |
| k4-tr-minilm-n50-bigram | 0.5561 | +0.0048 | [-0.0318, +0.0490] | 0.8481 | 0.8481 | 11/24/15 | 50 | 0.1484 | 0.0588 |

## Δ by language (descriptive, no test)

| language | n | k4-minilm-n20-bigram | k4-m3-minilm-n50-bigram | k4-tr-minilm-n50-bigram |
|---|---|---|---|---|
| en | 8 | -0.0716 (8) | +0.1368 (8) | +0.1062 (8) |
| vi+ | 29 | -0.0360 (29) | +0.0094 (29) | +0.0102 (29) |
| vi- | 13 | -0.0223 (13) | -0.0287 (13) | -0.0695 (13) |
