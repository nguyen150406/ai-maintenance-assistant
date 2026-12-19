# a3-crag-lite: recall@10 on dev/xl, baseline g5-minilm-stage.xl

Baseline mean 0.3387. Paired randomization test (10000 sign flips, seed 0); Holm across the 7 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-q10-r1.xl | 0.3426 | +0.0040 | [-0.0048, +0.0144] | 0.4589 | 0.7984 | 4/43/3 | 50 | 0.0354 | 0.0140 |
| a3-crag-q30-r1.xl | 0.3512 | +0.0126 | [-0.0054, +0.0355] | 0.2816 | 0.7984 | 7/38/5 | 50 | 0.0764 | 0.0303 |
| a3-crag-q50-r1.xl | 0.3563 | +0.0176 | [-0.0071, +0.0475] | 0.2401 | 0.7984 | 10/32/8 | 50 | 0.1003 | 0.0397 |
| a3-crag-q70-r1.xl | 0.3626 | +0.0240 | [-0.0023, +0.0542] | 0.1180 | 0.7079 | 12/30/8 | 50 | 0.1052 | 0.0417 |
| a3-crag-q90-r1.xl | 0.3600 | +0.0214 | [-0.0053, +0.0519] | 0.1753 | 0.7984 | 13/26/11 | 50 | 0.1070 | 0.0424 |
| a3-crag-always-r1.xl | 0.3608 | +0.0222 | [-0.0047, +0.0525] | 0.1597 | 0.7984 | 14/25/11 | 50 | 0.1070 | 0.0424 |
| a3-crag-always-r2.xl | 0.3711 | +0.0324 | [+0.0041, +0.0639] | 0.0397 | 0.2779 | 16/27/7 | 50 | 0.1099 | 0.0435 |
