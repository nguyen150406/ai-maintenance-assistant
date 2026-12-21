# course-metrics: f1@10 on dev, baseline tfidf-syllable-fold

Baseline mean 0.2002. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| bm25-syllable-fold | 0.2280 | +0.0278 | [+0.0094, +0.0457] | 0.0047 | 0.0094 | 19/27/4 | 50 | 0.0663 | 0.0262 |
| dense-e5-small | 0.2553 | +0.0551 | [+0.0163, +0.0913] | 0.0056 | 0.0094 | 28/12/10 | 50 | 0.1350 | 0.0534 |
| hybrid-e5-small | 0.2708 | +0.0706 | [+0.0387, +0.1022] | 0.0002 | 0.0006 | 30/14/6 | 50 | 0.1154 | 0.0457 |
