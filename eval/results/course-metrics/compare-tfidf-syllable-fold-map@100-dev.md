# course-metrics: map@100 on dev, baseline tfidf-syllable-fold

Baseline mean 0.2456. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| bm25-syllable-fold | 0.2864 | +0.0408 | [+0.0200, +0.0650] | 0.0002 | 0.0004 | 35/3/12 | 50 | 0.0815 | 0.0323 |
| dense-e5-small | 0.3042 | +0.0586 | [-0.0038, +0.1178] | 0.0672 | 0.0672 | 33/1/16 | 50 | 0.2202 | 0.0872 |
| hybrid-e5-small | 0.3341 | +0.0885 | [+0.0519, +0.1256] | 0.0001 | 0.0003 | 42/1/7 | 50 | 0.1346 | 0.0533 |
