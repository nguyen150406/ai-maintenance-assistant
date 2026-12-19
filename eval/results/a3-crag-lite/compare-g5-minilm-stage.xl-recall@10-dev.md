# a3-crag-lite: recall@10 on dev/xl, baseline g5-minilm-stage.xl

Baseline mean 0.3387. Paired randomization test (10000 sign flips, seed 0); Holm across the 2 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-always-r1.xl | 0.3608 | +0.0222 | [-0.0047, +0.0525] | 0.1597 | 0.1597 | 14/25/11 | 50 | 0.1070 | 0.0424 |
| a3-crag-always-r2.xl | 0.3711 | +0.0324 | [+0.0041, +0.0639] | 0.0397 | 0.0794 | 16/27/7 | 50 | 0.1099 | 0.0435 |
