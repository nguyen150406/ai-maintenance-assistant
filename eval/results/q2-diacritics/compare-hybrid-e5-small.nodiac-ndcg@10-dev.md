# q2-diacritics: ndcg@10 on dev/nodiac, baseline hybrid-e5-small.nodiac

Baseline mean 0.3646. Paired randomization test (10000 sign flips, seed 0); Holm across the 5 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| q2-vit5-fuse.nodiac | 0.4501 | +0.0854 | [+0.0335, +0.1389] | 0.0047 | 0.0235 | 17/6/6 | 29 | 0.1468 | 0.0763 |
| q2-vit5-replace.nodiac | 0.4714 | +0.1068 | [+0.0218, +0.1900] | 0.0221 | 0.0594 | 19/2/8 | 29 | 0.2374 | 0.1235 |
| q2-bigram-fuse.nodiac | 0.4424 | +0.0778 | [+0.0267, +0.1287] | 0.0062 | 0.0248 | 19/4/6 | 29 | 0.1433 | 0.0745 |
| q2-bigram-replace.nodiac | 0.4612 | +0.0966 | [+0.0208, +0.1709] | 0.0198 | 0.0594 | 19/2/8 | 29 | 0.2094 | 0.1089 |
| q2-folded.nodiac | 0.3468 | -0.0178 | [-0.0762, +0.0388] | 0.5463 | 0.5463 | 12/3/14 | 29 | 0.1587 | 0.0825 |
