# r1-analyzers: ndcg@10 on dev/nodiac, baseline bm25-v1.nodiac

Baseline mean 0.1988. Paired randomization test (10000 sign flips, seed 0); Holm across the 10 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| bm25-dual-syllable.nodiac | 0.2969 | +0.0982 | [+0.0429, +0.1483] | 0.0018 | 0.0153 | 21/6/2 | 29 | 0.1481 | 0.0770 |
| bm25-dual-word.nodiac | 0.3039 | +0.1051 | [+0.0453, +0.1640] | 0.0017 | 0.0153 | 20/8/1 | 29 | 0.1677 | 0.0872 |
| bm25-syllable-fold-stop.nodiac | 0.4126 | +0.2138 | [+0.0876, +0.3321] | 0.0017 | 0.0153 | 21/2/6 | 29 | 0.3400 | 0.1768 |
| bm25-syllable-fold.nodiac | 0.4094 | +0.2107 | [+0.0875, +0.3259] | 0.0015 | 0.0150 | 21/2/6 | 29 | 0.3329 | 0.1731 |
| bm25-syllable-stop.nodiac | 0.1829 | -0.0159 | [-0.0443, +0.0001] | 0.1922 | 0.7687 | 2/23/4 | 29 | 0.0722 | 0.0375 |
| bm25-syllable.nodiac | 0.1854 | -0.0133 | [-0.0400, +0.0000] | 1.0000 | 1.0000 | 0/28/1 | 29 | 0.0718 | 0.0374 |
| bm25-word-fold-stop.nodiac | 0.3924 | +0.1937 | [+0.0689, +0.3103] | 0.0047 | 0.0282 | 20/4/5 | 29 | 0.3402 | 0.1769 |
| bm25-word-fold.nodiac | 0.3826 | +0.1839 | [+0.0579, +0.3024] | 0.0079 | 0.0395 | 20/4/5 | 29 | 0.3429 | 0.1783 |
| bm25-word-stop.nodiac | 0.1738 | -0.0249 | [-0.0723, +0.0050] | 0.2919 | 0.8756 | 2/20/7 | 29 | 0.1179 | 0.0613 |
| bm25-word.nodiac | 0.1790 | -0.0198 | [-0.0659, +0.0076] | 0.6450 | 1.0000 | 4/20/5 | 29 | 0.1164 | 0.0605 |
