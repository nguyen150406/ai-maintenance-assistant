# course-metrics: f1@10 on dev/nodiac, baseline bm25-syllable.nodiac

Baseline mean 0.1329. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| bm25-syllable-fold.nodiac | 0.2645 | +0.1316 | [+0.0532, +0.1999] | 0.0013 | 0.0039 | 19/7/3 | 29 | 0.2046 | 0.1064 |
| bm25-word.nodiac | 0.1323 | -0.0006 | [-0.0086, +0.0068] | 0.8706 | 0.8706 | 2/25/2 | 29 | 0.0214 | 0.0111 |
| bm25-word-fold.nodiac | 0.2360 | +0.1031 | [+0.0263, +0.1719] | 0.0119 | 0.0238 | 19/7/3 | 29 | 0.2041 | 0.1061 |
