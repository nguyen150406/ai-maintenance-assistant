# t1-query-translation: ndcg@10 on dev/xl, baseline k3-minilm-n50-bigram.xl

Baseline mean 0.5223. Paired randomization test (10000 sign flips, seed 0); Holm across the 2 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| t1-qtr-both-minilm-n50-bigram.xl | 0.5641 | +0.0418 | [-0.0277, +0.1114] | 0.2523 | 0.2523 | 23/8/19 | 50 | 0.2543 | 0.1007 |
| t1-qtr-en-minilm-n50-bigram.xl | 0.5769 | +0.0546 | [-0.0126, +0.1220] | 0.1153 | 0.2306 | 22/14/14 | 50 | 0.2436 | 0.0965 |
