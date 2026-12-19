# a3-crag-lite: ndcg@10 on dev/nodiac, baseline k6-haiku-n20.nodiac

Baseline mean 0.7401. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-q30-haiku.nodiac | 0.7650 | +0.0249 | [-0.0220, +0.0767] | 0.3625 | 0.3625 | 7/18/4 | 29 | 0.1385 | 0.0720 |
