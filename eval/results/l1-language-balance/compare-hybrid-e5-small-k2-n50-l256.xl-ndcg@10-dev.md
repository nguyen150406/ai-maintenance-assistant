# l1-language-balance: ndcg@10 on dev/xl, baseline hybrid-e5-small-k2-n50-l256.xl

Baseline mean 0.5663. Paired randomization test (10000 sign flips, seed 0); Holm across the 4 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| l1-e5-split-rr50.xl | 0.6120 | +0.0457 | [+0.0152, +0.0820] | 0.0047 | 0.0047 | 18/27/5 | 50 | 0.1218 | 0.0482 |
| l1-e5-center-rr50.xl | 0.6749 | +0.1086 | [+0.0508, +0.1702] | 0.0003 | 0.0006 | 28/14/8 | 50 | 0.2214 | 0.0877 |
| l1-bge-m3-rr50.xl | 0.6896 | +0.1233 | [+0.0682, +0.1861] | 0.0001 | 0.0004 | 26/17/7 | 50 | 0.2149 | 0.0851 |
| l1-qwen3-rr50.xl | 0.7070 | +0.1407 | [+0.0752, +0.2099] | 0.0001 | 0.0004 | 30/14/6 | 50 | 0.2494 | 0.0987 |
