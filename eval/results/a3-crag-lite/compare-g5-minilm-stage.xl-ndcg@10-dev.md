# a3-crag-lite: ndcg@10 on dev/xl, baseline g5-minilm-stage.xl

Baseline mean 0.5503. Paired randomization test (10000 sign flips, seed 0); Holm across the 7 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-q10-r1.xl | 0.5714 | +0.0211 | [-0.0013, +0.0486] | 0.1252 | 0.1565 | 5/42/3 | 50 | 0.0926 | 0.0367 |
| a3-crag-q30-r1.xl | 0.5883 | +0.0380 | [+0.0069, +0.0764] | 0.0313 | 0.1565 | 9/33/8 | 50 | 0.1279 | 0.0506 |
| a3-crag-q50-r1.xl | 0.5908 | +0.0405 | [+0.0053, +0.0815] | 0.0410 | 0.1565 | 12/25/13 | 50 | 0.1395 | 0.0553 |
| a3-crag-q70-r1.xl | 0.6022 | +0.0519 | [+0.0150, +0.0944] | 0.0112 | 0.0672 | 16/21/13 | 50 | 0.1455 | 0.0576 |
| a3-crag-q90-r1.xl | 0.5972 | +0.0469 | [+0.0078, +0.0903] | 0.0314 | 0.1565 | 18/16/16 | 50 | 0.1519 | 0.0602 |
| a3-crag-always-r1.xl | 0.5975 | +0.0472 | [+0.0079, +0.0908] | 0.0314 | 0.1565 | 19/14/17 | 50 | 0.1519 | 0.0602 |
| a3-crag-always-r2.xl | 0.6091 | +0.0588 | [+0.0180, +0.1033] | 0.0091 | 0.0637 | 22/14/14 | 50 | 0.1572 | 0.0623 |
