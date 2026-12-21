# course-metrics: map@100 on dev, baseline bm25-word-fold

Baseline mean 0.2558. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| tfidf-word-fold | 0.2255 | -0.0303 | [-0.0574, -0.0083] | 0.0084 | 0.0084 | 20/2/28 | 50 | 0.0898 | 0.0356 |
