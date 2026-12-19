# q5-ablation: ndcg@10 on dev, baseline q5-hybrid-restore-filters

Baseline mean 0.5015. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| g5-minilm-stage | 0.5991 | +0.0976 | [+0.0360, +0.1566] | 0.0022 | 0.0022 | 36/3/11 | 50 | 0.2204 | 0.0873 |
