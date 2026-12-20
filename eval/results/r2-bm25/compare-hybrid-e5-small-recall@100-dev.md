# r2-bm25: recall@100 on dev, baseline hybrid-e5-small

Baseline mean 0.8143. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| hybrid-e5-small-k0.9-b0.4 | 0.8134 | -0.0009 | [-0.0103, +0.0086] | 1.0000 | 1.0000 | 2/45/3 | 50 | 0.0338 | 0.0134 |
