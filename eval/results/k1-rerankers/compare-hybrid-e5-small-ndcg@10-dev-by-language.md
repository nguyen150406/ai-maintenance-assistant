# k1-rerankers: ndcg@10 on dev, baseline hybrid-e5-small

Baseline mean 0.4451. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| hybrid-e5-small-rerank20 | 0.5377 | +0.0926 | [+0.0365, +0.1465] | 0.0012 | 0.0036 | 35/5/10 | 50 | 0.1970 | 0.0780 |
| hybrid-e5-small-rerank20-qwen3 | 0.5012 | +0.0562 | [+0.0105, +0.1018] | 0.0186 | 0.0372 | 33/6/11 | 50 | 0.1655 | 0.0655 |
| hybrid-e5-small-rerank20-vi | 0.4731 | +0.0280 | [-0.0457, +0.0972] | 0.4451 | 0.4451 | 29/5/16 | 50 | 0.2572 | 0.1018 |

## Δ by language (descriptive, no test)

| language | n | hybrid-e5-small-rerank20 | hybrid-e5-small-rerank20-qwen3 | hybrid-e5-small-rerank20-vi |
|---|---|---|---|---|
| en | 8 | +0.0856 (8) | +0.0869 (8) | +0.0727 (8) |
| vi+ | 29 | +0.1598 (29) | +0.0913 (29) | +0.1007 (29) |
| vi- | 13 | -0.0527 (13) | -0.0411 (13) | -0.1616 (13) |
