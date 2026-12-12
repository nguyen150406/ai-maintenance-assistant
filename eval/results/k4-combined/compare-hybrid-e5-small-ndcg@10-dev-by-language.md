# k4-combined: ndcg@10 on dev, baseline hybrid-e5-small

Baseline mean 0.4379. Paired randomization test (10000 sign flips, seed 0); Holm across the 5 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| k3-minilm-n50-bigram | 0.5513 | +0.1134 | [+0.0671, +0.1624] | 0.0001 | 0.0005 | 34/5/11 | 50 | 0.1769 | 0.0701 |
| k4-minilm-n20-bigram | 0.5131 | +0.0752 | [+0.0335, +0.1188] | 0.0008 | 0.0008 | 30/5/15 | 50 | 0.1552 | 0.0614 |
| k4-m3-minilm-n50-bigram | 0.5712 | +0.1333 | [+0.0772, +0.1935] | 0.0001 | 0.0005 | 32/5/13 | 50 | 0.2138 | 0.0846 |
| k4-tr-minilm-n50-bigram | 0.5561 | +0.1182 | [+0.0653, +0.1749] | 0.0001 | 0.0005 | 34/4/12 | 50 | 0.2025 | 0.0802 |
| q2-bigram-fuse-rr50 | 0.6662 | +0.2283 | [+0.1641, +0.2929] | 0.0001 | 0.0005 | 41/4/5 | 50 | 0.2360 | 0.0934 |

## Δ by language (descriptive, no test)

| language | n | k3-minilm-n50-bigram | k4-minilm-n20-bigram | k4-m3-minilm-n50-bigram | k4-tr-minilm-n50-bigram | q2-bigram-fuse-rr50 |
|---|---|---|---|---|---|---|
| en | 8 | +0.1116 (8) | +0.0400 (8) | +0.2484 (8) | +0.2178 (8) | +0.1757 (8) |
| vi+ | 29 | +0.0911 (29) | +0.0551 (29) | +0.1005 (29) | +0.1013 (29) | +0.2111 (29) |
| vi- | 13 | +0.1642 (13) | +0.1419 (13) | +0.1355 (13) | +0.0947 (13) | +0.2991 (13) |
