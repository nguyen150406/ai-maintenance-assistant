# k3-small-reranker: ndcg@10 on dev/nodiac, baseline hybrid-e5-small.nodiac

Baseline mean 0.3646. Paired randomization test (10000 sign flips, seed 0); Holm across the 5 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| hybrid-e5-small-k2-n50-l256.nodiac | 0.4674 | +0.1027 | [+0.0362, +0.1728] | 0.0059 | 0.0236 | 20/0/9 | 29 | 0.1926 | 0.1002 |
| k3-minilm-int8-n50.nodiac | 0.3842 | +0.0196 | [-0.0698, +0.1071] | 0.6690 | 1.0000 | 16/2/11 | 29 | 0.2435 | 0.1266 |
| k3-minilm-n20.nodiac | 0.3889 | +0.0243 | [-0.0468, +0.0951] | 0.5297 | 1.0000 | 16/2/11 | 29 | 0.2002 | 0.1041 |
| k3-minilm-n50-bigram.nodiac | 0.5280 | +0.1633 | [+0.0862, +0.2386] | 0.0004 | 0.0020 | 22/1/6 | 29 | 0.2116 | 0.1100 |
| k3-minilm-n50.nodiac | 0.3770 | +0.0123 | [-0.0798, +0.1000] | 0.7880 | 1.0000 | 14/2/13 | 29 | 0.2481 | 0.1290 |
