# k2-rerank-depth: ndcg@10 on dev, baseline hybrid-e5-small

Baseline mean 0.4451. Paired randomization test (10000 sign flips, seed 0); Holm across the 6 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| hybrid-e5-small-k2-n10-l256 | 0.4840 | +0.0390 | [+0.0011, +0.0742] | 0.0457 | 0.0504 | 33/6/11 | 50 | 0.1335 | 0.0529 |
| hybrid-e5-small-k2-n10-l512 | 0.4892 | +0.0441 | [+0.0079, +0.0783] | 0.0194 | 0.0504 | 33/6/11 | 50 | 0.1287 | 0.0510 |
| hybrid-e5-small-k2-n20-l256 | 0.5238 | +0.0788 | [+0.0127, +0.1385] | 0.0168 | 0.0504 | 35/5/10 | 50 | 0.2265 | 0.0897 |
| hybrid-e5-small-k2-n20-l512 | 0.5377 | +0.0926 | [+0.0365, +0.1465] | 0.0012 | 0.0048 | 35/5/10 | 50 | 0.1970 | 0.0780 |
| hybrid-e5-small-k2-n50-l256 | 0.5872 | +0.1421 | [+0.0605, +0.2161] | 0.0005 | 0.0030 | 36/5/9 | 50 | 0.2827 | 0.1120 |
| hybrid-e5-small-k2-n50-l512 | 0.5891 | +0.1440 | [+0.0624, +0.2186] | 0.0006 | 0.0030 | 37/4/9 | 50 | 0.2836 | 0.1123 |
