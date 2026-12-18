# t1-query-translation: ndcg@10 on dev, baseline k3-minilm-n50-bigram

Baseline mean 0.5513. Paired randomization test (10000 sign flips, seed 0); Holm across the 2 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| t1-qtr-both-minilm-n50-bigram | 0.5302 | -0.0211 | [-0.0730, +0.0372] | 0.4829 | 0.8129 | 11/13/26 | 50 | 0.2019 | 0.0800 |
| t1-qtr-en-minilm-n50-bigram | 0.5735 | +0.0222 | [-0.0153, +0.0718] | 0.4065 | 0.8129 | 4/41/5 | 50 | 0.1615 | 0.0639 |

## Δ by language (descriptive, no test)

| language | n | t1-qtr-both-minilm-n50-bigram | t1-qtr-en-minilm-n50-bigram |
|---|---|---|---|
| en | 8 | +0.1435 (8) | +0.1435 (8) |
| vi+ | 29 | -0.0268 (29) | +0.0000 (29) |
| vi- | 13 | -0.1096 (13) | -0.0029 (13) |
