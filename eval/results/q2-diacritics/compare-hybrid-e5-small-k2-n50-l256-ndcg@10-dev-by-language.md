# q2-diacritics: ndcg@10 on dev, baseline hybrid-e5-small-k2-n50-l256

Baseline mean 0.5896. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| q2-vit5-fuse-rr50 | 0.6454 | +0.0558 | [+0.0020, +0.1196] | 0.0824 | 0.1648 | 8/38/4 | 50 | 0.2173 | 0.0860 |
| q2-bigram-fuse-rr50 | 0.6662 | +0.0766 | [+0.0220, +0.1422] | 0.0058 | 0.0174 | 10/38/2 | 50 | 0.2203 | 0.0872 |
| q2-folded-rr50 | 0.5957 | +0.0061 | [-0.0075, +0.0226] | 0.4926 | 0.4926 | 5/39/6 | 50 | 0.0552 | 0.0219 |

## Δ by language (descriptive, no test)

| language | n | q2-vit5-fuse-rr50 | q2-bigram-fuse-rr50 | q2-folded-rr50 |
|---|---|---|---|---|
| en | 8 | +0.0000 (8) | +0.0000 (8) | +0.0323 (8) |
| vi+ | 29 | +0.0000 (29) | +0.0000 (29) | +0.0051 (29) |
| vi- | 13 | +0.2148 (13) | +0.2947 (13) | -0.0078 (13) |
