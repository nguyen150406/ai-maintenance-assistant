# a3-crag-lite: recall@10 on dev/nodiac, baseline g5-minilm-stage.nodiac

Baseline mean 0.3490. Paired randomization test (10000 sign flips, seed 0); Holm across the 2 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-always-r1.nodiac | 0.3629 | +0.0139 | [-0.0153, +0.0419] | 0.3568 | 0.7135 | 6/21/2 | 29 | 0.0789 | 0.0410 |
| a3-crag-always-r2.nodiac | 0.3379 | -0.0111 | [-0.0532, +0.0273] | 0.6165 | 0.7135 | 4/19/6 | 29 | 0.1119 | 0.0582 |
