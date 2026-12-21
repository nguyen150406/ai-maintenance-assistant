# course-metrics: ndcg@10 on dev, baseline bm25-syllable-fold

Baseline mean 0.3519. Paired randomization test (10000 sign flips, seed 0); Holm across the 4 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| bm25-v1 | 0.3303 | -0.0216 | [-0.0764, +0.0389] | 0.4876 | 0.7535 | 18/9/23 | 50 | 0.2114 | 0.0837 |
| bm25-syllable | 0.3236 | -0.0283 | [-0.0811, +0.0309] | 0.3471 | 0.7535 | 17/10/23 | 50 | 0.2051 | 0.0812 |
| bm25-word | 0.3176 | -0.0343 | [-0.0875, +0.0266] | 0.2512 | 0.7535 | 16/9/25 | 50 | 0.2062 | 0.0816 |
| bm25-word-fold | 0.3264 | -0.0255 | [-0.0535, +0.0024] | 0.0768 | 0.3072 | 17/10/23 | 50 | 0.1003 | 0.0397 |
