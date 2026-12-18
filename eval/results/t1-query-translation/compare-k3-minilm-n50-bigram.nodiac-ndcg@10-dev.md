# t1-query-translation: ndcg@10 on dev/nodiac, baseline k3-minilm-n50-bigram.nodiac

Baseline mean 0.5586. Paired randomization test (10000 sign flips, seed 0); Holm across the 2 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| t1-qtr-both-minilm-n50-bigram.nodiac | 0.5292 | -0.0294 | [-0.0794, +0.0152] | 0.2671 | 0.5341 | 5/11/13 | 29 | 0.1348 | 0.0701 |
| t1-qtr-en-minilm-n50-bigram.nodiac | 0.5586 | +0.0000 | [+0.0000, +0.0000] | 1.0000 | 1.0000 | 0/29/0 | 29 | 0.0000 | 0.0000 |
