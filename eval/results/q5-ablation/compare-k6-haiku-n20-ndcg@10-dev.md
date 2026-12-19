# q5-ablation: ndcg@10 on dev, baseline k6-haiku-n20

Baseline mean 0.7737. Paired randomization test (10000 sign flips, seed 0); Holm across the 2 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| q5-haiku-no-restore | 0.7191 | -0.0547 | [-0.1096, -0.0113] | 0.0236 | 0.0236 | 1/40/9 | 50 | 0.1792 | 0.0709 |
| q5-haiku-no-filters | 0.7189 | -0.0548 | [-0.0977, -0.0196] | 0.0014 | 0.0028 | 7/23/20 | 50 | 0.1421 | 0.0563 |
