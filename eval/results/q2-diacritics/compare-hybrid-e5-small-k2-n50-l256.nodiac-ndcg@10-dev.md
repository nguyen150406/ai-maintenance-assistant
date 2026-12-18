# q2-diacritics: ndcg@10 on dev/nodiac, baseline hybrid-e5-small-k2-n50-l256.nodiac

Baseline mean 0.4674. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| q2-vit5-fuse-rr50.nodiac | 0.6433 | +0.1760 | [+0.0924, +0.2638] | 0.0002 | 0.0006 | 23/1/5 | 29 | 0.2406 | 0.1251 |
| q2-bigram-fuse-rr50.nodiac | 0.6407 | +0.1734 | [+0.0718, +0.2691] | 0.0010 | 0.0020 | 26/1/2 | 29 | 0.2765 | 0.1438 |
| q2-folded-rr50.nodiac | 0.4612 | -0.0062 | [-0.0437, +0.0358] | 0.7747 | 0.7747 | 11/5/13 | 29 | 0.1109 | 0.0576 |
