# a3-crag-lite: recall@10 on dev/nodiac, baseline g5-minilm-stage.nodiac

Baseline mean 0.3490. Paired randomization test (10000 sign flips, seed 0); Holm across the 7 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-q10-r1.nodiac | 0.3605 | +0.0115 | [+0.0000, +0.0267] | 0.2455 | 1.0000 | 3/26/0 | 29 | 0.0380 | 0.0197 |
| a3-crag-q30-r1.nodiac | 0.3556 | +0.0067 | [-0.0211, +0.0332] | 0.6608 | 1.0000 | 4/23/2 | 29 | 0.0741 | 0.0385 |
| a3-crag-q50-r1.nodiac | 0.3629 | +0.0139 | [-0.0153, +0.0419] | 0.3568 | 1.0000 | 6/21/2 | 29 | 0.0789 | 0.0410 |
| a3-crag-q70-r1.nodiac | 0.3629 | +0.0139 | [-0.0153, +0.0419] | 0.3568 | 1.0000 | 6/21/2 | 29 | 0.0789 | 0.0410 |
| a3-crag-q90-r1.nodiac | 0.3629 | +0.0139 | [-0.0153, +0.0419] | 0.3568 | 1.0000 | 6/21/2 | 29 | 0.0789 | 0.0410 |
| a3-crag-always-r1.nodiac | 0.3629 | +0.0139 | [-0.0153, +0.0419] | 0.3568 | 1.0000 | 6/21/2 | 29 | 0.0789 | 0.0410 |
| a3-crag-always-r2.nodiac | 0.3379 | -0.0111 | [-0.0532, +0.0273] | 0.6165 | 1.0000 | 4/19/6 | 29 | 0.1119 | 0.0582 |
