# course-metrics: f1@10 on dev, baseline bm25-word-fold

Baseline mean 0.2113. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| tfidf-word-fold | 0.2083 | -0.0030 | [-0.0164, +0.0102] | 0.6691 | 0.6691 | 9/30/11 | 50 | 0.0483 | 0.0191 |
