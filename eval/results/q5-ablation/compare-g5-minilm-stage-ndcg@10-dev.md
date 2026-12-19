# q5-ablation: ndcg@10 on dev, baseline g5-minilm-stage

Baseline mean 0.5991. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| k6-haiku-n20 | 0.7737 | +0.1747 | [+0.1300, +0.2262] | 0.0001 | 0.0003 | 45/3/2 | 50 | 0.1761 | 0.0697 |
| q5-minilm-no-restore | 0.5441 | -0.0550 | [-0.1028, -0.0142] | 0.0177 | 0.0177 | 1/40/9 | 50 | 0.1639 | 0.0649 |
| k3-minilm-n50-bigram | 0.5435 | -0.0556 | [-0.0995, -0.0200] | 0.0008 | 0.0016 | 3/31/16 | 50 | 0.1450 | 0.0574 |
