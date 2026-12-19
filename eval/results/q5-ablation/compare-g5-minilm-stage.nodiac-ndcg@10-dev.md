# q5-ablation: ndcg@10 on dev/nodiac, baseline g5-minilm-stage.nodiac

Baseline mean 0.5774. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| k6-haiku-n20.nodiac | 0.7401 | +0.1628 | [+0.1095, +0.2191] | 0.0001 | 0.0003 | 25/1/3 | 29 | 0.1521 | 0.0791 |
| q5-minilm-no-restore.nodiac | 0.3855 | -0.1919 | [-0.2864, -0.1022] | 0.0002 | 0.0004 | 9/0/20 | 29 | 0.2576 | 0.1339 |
| k3-minilm-n50-bigram.nodiac | 0.5538 | -0.0235 | [-0.0506, +0.0027] | 0.1051 | 0.1051 | 3/17/9 | 29 | 0.0744 | 0.0387 |
