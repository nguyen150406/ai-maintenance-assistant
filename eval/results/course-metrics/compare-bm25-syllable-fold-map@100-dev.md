# course-metrics: map@100 on dev, baseline bm25-syllable-fold

Baseline mean 0.2864. Paired randomization test (10000 sign flips, seed 0); Holm across the 4 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| bm25-v1 | 0.2727 | -0.0137 | [-0.0590, +0.0356] | 0.5941 | 0.8457 | 17/4/29 | 50 | 0.1716 | 0.0680 |
| bm25-syllable | 0.2663 | -0.0202 | [-0.0628, +0.0277] | 0.4229 | 0.8457 | 17/4/29 | 50 | 0.1645 | 0.0651 |
| bm25-word | 0.2579 | -0.0285 | [-0.0710, +0.0175] | 0.2251 | 0.6752 | 16/3/31 | 50 | 0.1600 | 0.0634 |
| bm25-word-fold | 0.2558 | -0.0306 | [-0.0523, -0.0117] | 0.0020 | 0.0080 | 16/3/31 | 50 | 0.0743 | 0.0294 |
