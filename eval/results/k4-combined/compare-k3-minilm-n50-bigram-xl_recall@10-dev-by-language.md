# k4-combined: xl_recall@10 on dev, baseline k3-minilm-n50-bigram

Baseline mean 0.0408. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| k4-minilm-n20-bigram | 0.0179 | -0.0229 | [-0.0583, +0.0000] | 0.4964 | 0.4964 | 0/30/2 | 32 | 0.0906 | 0.0448 |
| k4-m3-minilm-n50-bigram | 0.1184 | +0.0776 | [+0.0152, +0.1443] | 0.0288 | 0.0864 | 7/24/1 | 32 | 0.1918 | 0.0949 |
| k4-tr-minilm-n50-bigram | 0.0938 | +0.0530 | [+0.0082, +0.1071] | 0.0575 | 0.1150 | 6/25/1 | 32 | 0.1463 | 0.0724 |

## Δ by language (descriptive, no test)

| language | n | k4-minilm-n20-bigram | k4-m3-minilm-n50-bigram | k4-tr-minilm-n50-bigram |
|---|---|---|---|---|
| en | 8 | -0.0917 (8) | +0.1677 (8) | +0.1154 (8) |
| vi+ | 29 | +0.0000 (19) | +0.0601 (19) | +0.0407 (19) |
| vi- | 13 | +0.0000 (5) | +0.0000 (5) | +0.0000 (5) |
