# q5-ablation: ndcg@10 on dev/nodiac, baseline q5-hybrid-restore-filters.nodiac

Baseline mean 0.4681. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| g5-minilm-stage.nodiac | 0.5774 | +0.1092 | [+0.0562, +0.1639] | 0.0002 | 0.0002 | 20/2/7 | 29 | 0.1470 | 0.0764 |
