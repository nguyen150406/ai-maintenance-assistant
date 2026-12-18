# k5-cascade: ndcg@10 on dev/nodiac, baseline k3-minilm-n50-bigram.nodiac

Baseline mean 0.5586. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| k5-cascade-bge-n5.nodiac | 0.5824 | +0.0238 | [+0.0076, +0.0431] | 0.0045 | 0.0045 | 14/10/5 | 29 | 0.0498 | 0.0259 |
| k5-cascade-bge-n10.nodiac | 0.6060 | +0.0474 | [+0.0282, +0.0682] | 0.0003 | 0.0006 | 21/3/5 | 29 | 0.0574 | 0.0298 |
| k5-cascade-bge-n20.nodiac | 0.6520 | +0.0934 | [+0.0515, +0.1417] | 0.0002 | 0.0006 | 21/2/6 | 29 | 0.1246 | 0.0648 |
