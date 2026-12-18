# l1-language-balance: ndcg@10 on dev, baseline hybrid-e5-small-k2-n50-l256

Baseline mean 0.5896. Paired randomization test (10000 sign flips, seed 0); Holm across the 4 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| l1-e5-split-rr50 | 0.5867 | -0.0029 | [-0.0124, +0.0056] | 0.5533 | 1.0000 | 4/40/6 | 50 | 0.0329 | 0.0130 |
| l1-e5-center-rr50 | 0.6090 | +0.0194 | [-0.0114, +0.0612] | 0.4707 | 1.0000 | 7/31/12 | 50 | 0.1374 | 0.0544 |
| l1-bge-m3-rr50 | 0.6214 | +0.0318 | [-0.0049, +0.0758] | 0.1460 | 0.5839 | 12/27/11 | 50 | 0.1508 | 0.0597 |
| l1-qwen3-rr50 | 0.6077 | +0.0181 | [-0.0361, +0.0749] | 0.5451 | 1.0000 | 13/27/10 | 50 | 0.2022 | 0.0801 |

## Δ by language (descriptive, no test)

| language | n | l1-e5-split-rr50 | l1-e5-center-rr50 | l1-bge-m3-rr50 | l1-qwen3-rr50 |
|---|---|---|---|---|---|
| en | 8 | +0.0044 (8) | +0.1666 (8) | +0.2212 (8) | +0.2603 (8) |
| vi+ | 29 | +0.0004 (29) | -0.0098 (29) | -0.0031 (29) | -0.0364 (29) |
| vi- | 13 | -0.0147 (13) | -0.0062 (13) | -0.0068 (13) | -0.0095 (13) |
