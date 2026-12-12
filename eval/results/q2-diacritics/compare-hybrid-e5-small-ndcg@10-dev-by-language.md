# q2-diacritics: ndcg@10 on dev, baseline hybrid-e5-small

Baseline mean 0.4379. Paired randomization test (10000 sign flips, seed 0); Holm across the 5 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| q2-vit5-fuse | 0.4533 | +0.0154 | [-0.0080, +0.0510] | 0.4981 | 0.9961 | 7/40/3 | 50 | 0.1137 | 0.0450 |
| q2-vit5-replace | 0.4428 | +0.0049 | [-0.0260, +0.0475] | 0.9027 | 0.9961 | 5/39/6 | 50 | 0.1350 | 0.0535 |
| q2-bigram-fuse | 0.4705 | +0.0326 | [+0.0036, +0.0721] | 0.0476 | 0.2380 | 9/40/1 | 50 | 0.1272 | 0.0504 |
| q2-bigram-replace | 0.4738 | +0.0359 | [-0.0011, +0.0840] | 0.1097 | 0.4388 | 6/39/5 | 50 | 0.1567 | 0.0621 |
| q2-folded | 0.4120 | -0.0259 | [-0.0705, +0.0090] | 0.2411 | 0.7232 | 11/32/7 | 50 | 0.1436 | 0.0569 |

## Δ by language (descriptive, no test)

| language | n | q2-vit5-fuse | q2-vit5-replace | q2-bigram-fuse | q2-bigram-replace | q2-folded |
|---|---|---|---|---|---|---|
| en | 8 | +0.0000 (8) | +0.0000 (8) | +0.0000 (8) | +0.0000 (8) | +0.0311 (8) |
| vi+ | 29 | +0.0000 (29) | +0.0000 (29) | +0.0000 (29) | +0.0000 (29) | +0.0054 (29) |
| vi- | 13 | +0.0591 (13) | +0.0189 (13) | +0.1255 (13) | +0.1382 (13) | -0.1309 (13) |
