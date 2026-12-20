# r2-bm25: ndcg@10 on dev, baseline r2-syllable-fold-k1.5-b0.75

Baseline mean 0.3626. Paired randomization test (10000 sign flips, seed 0); Holm across the 2 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| r2-syllable-fold-k0.9-b0.4 | 0.3880 | +0.0254 | [+0.0044, +0.0464] | 0.0220 | 0.0220 | 23/11/16 | 50 | 0.0763 | 0.0302 |
| tfidf-syllable-fold | 0.3011 | -0.0615 | [-0.0934, -0.0299] | 0.0004 | 0.0008 | 10/9/31 | 50 | 0.1165 | 0.0461 |

## Δ by language (descriptive, no test)

| language | n | r2-syllable-fold-k0.9-b0.4 | tfidf-syllable-fold |
|---|---|---|---|
| en | 8 | +0.0235 (8) | -0.0008 (8) |
| vi+ | 29 | +0.0217 (29) | -0.0629 (29) |
| vi- | 13 | +0.0348 (13) | -0.0958 (13) |
