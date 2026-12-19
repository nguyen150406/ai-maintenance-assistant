# a3-crag-lite: ndcg@10 on dev, baseline g5-minilm-stage

Baseline mean 0.5991. Paired randomization test (10000 sign flips, seed 0); Holm across the 7 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-q10-r1 | 0.6031 | +0.0041 | [-0.0004, +0.0109] | 0.5077 | 1.0000 | 2/47/1 | 50 | 0.0214 | 0.0085 |
| a3-crag-q30-r1 | 0.6148 | +0.0157 | [+0.0004, +0.0345] | 0.0824 | 0.5767 | 7/40/3 | 50 | 0.0626 | 0.0248 |
| a3-crag-q50-r1 | 0.6143 | +0.0152 | [-0.0014, +0.0345] | 0.1101 | 0.6605 | 9/36/5 | 50 | 0.0660 | 0.0261 |
| a3-crag-q70-r1 | 0.6121 | +0.0130 | [-0.0051, +0.0334] | 0.2121 | 1.0000 | 13/29/8 | 50 | 0.0703 | 0.0278 |
| a3-crag-q90-r1 | 0.6130 | +0.0139 | [-0.0059, +0.0364] | 0.2127 | 1.0000 | 14/25/11 | 50 | 0.0770 | 0.0305 |
| a3-crag-always-r1 | 0.6101 | +0.0111 | [-0.0098, +0.0339] | 0.3374 | 1.0000 | 14/24/12 | 50 | 0.0801 | 0.0317 |
| a3-crag-always-r2 | 0.6081 | +0.0091 | [-0.0145, +0.0344] | 0.4741 | 1.0000 | 13/26/11 | 50 | 0.0883 | 0.0350 |
