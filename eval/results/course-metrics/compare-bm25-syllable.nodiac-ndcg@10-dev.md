# course-metrics: ndcg@10 on dev/nodiac, baseline bm25-syllable.nodiac

Baseline mean 0.1805. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| bm25-syllable-fold.nodiac | 0.4005 | +0.2200 | [+0.1043, +0.3299] | 0.0006 | 0.0018 | 21/3/5 | 29 | 0.3140 | 0.1633 |
| bm25-word.nodiac | 0.1750 | -0.0055 | [-0.0224, +0.0074] | 0.6432 | 0.6432 | 4/20/5 | 29 | 0.0429 | 0.0223 |
| bm25-word-fold.nodiac | 0.3740 | +0.1935 | [+0.0746, +0.3057] | 0.0031 | 0.0062 | 20/5/4 | 29 | 0.3231 | 0.1680 |
