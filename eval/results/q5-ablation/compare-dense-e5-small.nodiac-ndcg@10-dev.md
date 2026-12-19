# q5-ablation: ndcg@10 on dev/nodiac, baseline dense-e5-small.nodiac

Baseline mean 0.2267. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| hybrid-e5-small.nodiac | 0.3618 | +0.1352 | [+0.0685, +0.2026] | 0.0001 | 0.0001 | 20/2/7 | 29 | 0.1921 | 0.0999 |
