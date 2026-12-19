# a3-crag-lite: mrr@10 on dev/nodiac, baseline g5-minilm-stage.nodiac

Baseline mean 0.8178. Paired randomization test (10000 sign flips, seed 0); Holm across the 2 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-always-r1.nodiac | 0.8279 | +0.0101 | [-0.0577, +0.0756] | 0.9014 | 0.9014 | 3/22/4 | 29 | 0.1863 | 0.0969 |
| a3-crag-always-r2.nodiac | 0.7645 | -0.0533 | [-0.1483, +0.0268] | 0.2793 | 0.5585 | 2/22/5 | 29 | 0.2450 | 0.1274 |
