# a3-crag-lite: mrr@10 on dev/nodiac, baseline g5-minilm-stage.nodiac

Baseline mean 0.8178. Paired randomization test (10000 sign flips, seed 0); Holm across the 7 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-q10-r1.nodiac | 0.8339 | +0.0161 | [-0.0517, +0.0805] | 0.8718 | 1.0000 | 3/25/1 | 29 | 0.1847 | 0.0960 |
| a3-crag-q30-r1.nodiac | 0.8296 | +0.0118 | [-0.0560, +0.0773] | 0.8718 | 1.0000 | 3/23/3 | 29 | 0.1860 | 0.0967 |
| a3-crag-q50-r1.nodiac | 0.8296 | +0.0118 | [-0.0560, +0.0773] | 0.8718 | 1.0000 | 3/23/3 | 29 | 0.1860 | 0.0967 |
| a3-crag-q70-r1.nodiac | 0.8296 | +0.0118 | [-0.0560, +0.0773] | 0.8718 | 1.0000 | 3/23/3 | 29 | 0.1860 | 0.0967 |
| a3-crag-q90-r1.nodiac | 0.8279 | +0.0101 | [-0.0577, +0.0756] | 0.9014 | 1.0000 | 3/22/4 | 29 | 0.1863 | 0.0969 |
| a3-crag-always-r1.nodiac | 0.8279 | +0.0101 | [-0.0577, +0.0756] | 0.9014 | 1.0000 | 3/22/4 | 29 | 0.1863 | 0.0969 |
| a3-crag-always-r2.nodiac | 0.7645 | -0.0533 | [-0.1483, +0.0268] | 0.2793 | 1.0000 | 2/22/5 | 29 | 0.2450 | 0.1274 |
