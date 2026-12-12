# k4-combined: ndcg@10 on dev/nodiac, baseline hybrid-e5-small.nodiac

Baseline mean 0.3646. Paired randomization test (10000 sign flips, seed 0); Holm across the 5 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| k3-minilm-n50-bigram.nodiac | 0.5280 | +0.1633 | [+0.0862, +0.2386] | 0.0004 | 0.0009 | 22/1/6 | 29 | 0.2116 | 0.1100 |
| k4-minilm-n20-bigram.nodiac | 0.5226 | +0.1579 | [+0.0844, +0.2294] | 0.0003 | 0.0009 | 23/0/6 | 29 | 0.2024 | 0.1052 |
| k4-m3-minilm-n50-bigram.nodiac | 0.5390 | +0.1743 | [+0.1002, +0.2454] | 0.0002 | 0.0008 | 23/1/5 | 29 | 0.2013 | 0.1047 |
| k4-tr-minilm-n50-bigram.nodiac | 0.5053 | +0.1407 | [+0.0750, +0.2033] | 0.0003 | 0.0009 | 23/1/5 | 29 | 0.1785 | 0.0928 |
| q2-bigram-fuse-rr50.nodiac | 0.6407 | +0.2761 | [+0.1916, +0.3592] | 0.0001 | 0.0005 | 26/0/3 | 29 | 0.2339 | 0.1216 |
