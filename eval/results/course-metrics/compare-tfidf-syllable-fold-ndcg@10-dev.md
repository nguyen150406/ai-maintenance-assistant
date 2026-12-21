# course-metrics: ndcg@10 on dev, baseline tfidf-syllable-fold

Baseline mean 0.2953. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| bm25-syllable-fold | 0.3519 | +0.0566 | [+0.0268, +0.0862] | 0.0004 | 0.0008 | 31/9/10 | 50 | 0.1090 | 0.0432 |
| dense-e5-small | 0.4064 | +0.1111 | [+0.0413, +0.1774] | 0.0027 | 0.0027 | 36/2/12 | 50 | 0.2487 | 0.0985 |
| hybrid-e5-small | 0.4307 | +0.1354 | [+0.0864, +0.1844] | 0.0001 | 0.0003 | 39/5/6 | 50 | 0.1764 | 0.0698 |
