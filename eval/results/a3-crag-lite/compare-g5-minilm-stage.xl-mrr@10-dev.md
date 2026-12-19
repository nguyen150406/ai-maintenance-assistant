# a3-crag-lite: mrr@10 on dev/xl, baseline g5-minilm-stage.xl

Baseline mean 0.7925. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-always-r1.xl | 0.8367 | +0.0442 | [+0.0050, +0.0958] | 0.0770 | 0.0770 | 5/43/2 | 50 | 0.1680 | 0.0665 |
