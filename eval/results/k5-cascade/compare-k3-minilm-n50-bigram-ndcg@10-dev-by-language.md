# k5-cascade: ndcg@10 on dev, baseline k3-minilm-n50-bigram

Baseline mean 0.5512. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| k5-cascade-bge-n5 | 0.5710 | +0.0198 | [+0.0100, +0.0304] | 0.0002 | 0.0003 | 21/26/3 | 50 | 0.0372 | 0.0147 |
| k5-cascade-bge-n10 | 0.5809 | +0.0296 | [+0.0166, +0.0431] | 0.0001 | 0.0003 | 32/10/8 | 50 | 0.0491 | 0.0195 |
| k5-cascade-bge-n20 | 0.6432 | +0.0920 | [+0.0542, +0.1346] | 0.0001 | 0.0003 | 39/6/5 | 50 | 0.1460 | 0.0578 |

## Δ by language (descriptive, no test)

| language | n | k5-cascade-bge-n5 | k5-cascade-bge-n10 | k5-cascade-bge-n20 |
|---|---|---|---|---|
| en | 8 | +0.0364 (8) | +0.0422 (8) | +0.0543 (8) |
| vi+ | 29 | +0.0165 (29) | +0.0310 (29) | +0.0969 (29) |
| vi- | 13 | +0.0168 (13) | +0.0189 (13) | +0.1041 (13) |
