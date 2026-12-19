# a3-crag-lite: mrr@10 on dev/xl, baseline g5-minilm-stage.xl

Baseline mean 0.7925. Paired randomization test (10000 sign flips, seed 0); Holm across the 7 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-q10-r1.xl | 0.8075 | +0.0150 | [-0.0075, +0.0475] | 0.4980 | 0.9959 | 2/46/2 | 50 | 0.1030 | 0.0408 |
| a3-crag-q30-r1.xl | 0.8292 | +0.0367 | [-0.0008, +0.0867] | 0.1545 | 0.6179 | 4/44/2 | 50 | 0.1612 | 0.0638 |
| a3-crag-q50-r1.xl | 0.8292 | +0.0367 | [-0.0008, +0.0867] | 0.1545 | 0.6179 | 4/44/2 | 50 | 0.1612 | 0.0638 |
| a3-crag-q70-r1.xl | 0.8367 | +0.0442 | [+0.0050, +0.0958] | 0.0770 | 0.5389 | 5/43/2 | 50 | 0.1680 | 0.0665 |
| a3-crag-q90-r1.xl | 0.8367 | +0.0442 | [+0.0050, +0.0958] | 0.0770 | 0.5389 | 5/43/2 | 50 | 0.1680 | 0.0665 |
| a3-crag-always-r1.xl | 0.8367 | +0.0442 | [+0.0050, +0.0958] | 0.0770 | 0.5389 | 5/43/2 | 50 | 0.1680 | 0.0665 |
| a3-crag-always-r2.xl | 0.8139 | +0.0214 | [-0.0306, +0.0797] | 0.5100 | 0.9959 | 5/40/5 | 50 | 0.2023 | 0.0801 |
