# r2-bm25: recall@100 on dev, baseline r2-syllable-fold-k1.5-b0.75

Baseline mean 0.7286. Paired randomization test (10000 sign flips, seed 0); Holm across the 2 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| r2-syllable-fold-k0.9-b0.4 | 0.7209 | -0.0077 | [-0.0399, +0.0219] | 0.6408 | 0.6408 | 7/34/9 | 50 | 0.1106 | 0.0438 |
| tfidf-syllable-fold | 0.6956 | -0.0329 | [-0.0565, -0.0123] | 0.0037 | 0.0074 | 5/30/15 | 50 | 0.0803 | 0.0318 |

## Δ by language (descriptive, no test)

| language | n | r2-syllable-fold-k0.9-b0.4 | tfidf-syllable-fold |
|---|---|---|---|
| en | 8 | +0.0303 (8) | +0.0088 (8) |
| vi+ | 29 | -0.0287 (29) | -0.0356 (29) |
| vi- | 13 | +0.0158 (13) | -0.0526 (13) |
