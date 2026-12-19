# q5-ablation: ndcg@10 on dev/nodiac, baseline bm25-syllable-fold.nodiac

Baseline mean 0.4005. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| hybrid-e5-small.nodiac | 0.3618 | -0.0386 | [-0.1164, +0.0384] | 0.3389 | 0.3389 | 14/2/13 | 29 | 0.2178 | 0.1132 |
