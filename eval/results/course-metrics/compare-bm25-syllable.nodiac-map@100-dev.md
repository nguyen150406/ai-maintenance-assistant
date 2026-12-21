# course-metrics: map@100 on dev/nodiac, baseline bm25-syllable.nodiac

Baseline mean 0.1541. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| bm25-syllable-fold.nodiac | 0.3162 | +0.1621 | [+0.0779, +0.2424] | 0.0008 | 0.0024 | 25/1/3 | 29 | 0.2288 | 0.1190 |
| bm25-word.nodiac | 0.1492 | -0.0049 | [-0.0203, +0.0056] | 0.6935 | 0.6935 | 16/8/5 | 29 | 0.0384 | 0.0199 |
| bm25-word-fold.nodiac | 0.2892 | +0.1351 | [+0.0547, +0.2094] | 0.0020 | 0.0040 | 23/1/5 | 29 | 0.2160 | 0.1123 |
