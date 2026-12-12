# l1-language-balance: xl_recall@10 on dev, baseline hybrid-e5-small-k2-n50-l256

Baseline mean 0.0408. Paired randomization test (10000 sign flips, seed 0); Holm across the 4 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| l1-e5-split-rr50 | 0.0467 | +0.0060 | [+0.0000, +0.0151] | 0.4971 | 0.4971 | 2/30/0 | 32 | 0.0235 | 0.0116 |
| l1-e5-center-rr50 | 0.0780 | +0.0372 | [+0.0028, +0.0844] | 0.1253 | 0.2506 | 4/28/0 | 32 | 0.1236 | 0.0612 |
| l1-bge-m3-rr50 | 0.1148 | +0.0741 | [+0.0280, +0.1266] | 0.0088 | 0.0300 | 8/24/0 | 32 | 0.1444 | 0.0715 |
| l1-qwen3-rr50 | 0.1297 | +0.0889 | [+0.0288, +0.1633] | 0.0075 | 0.0300 | 8/24/0 | 32 | 0.2001 | 0.0990 |

## Δ by language (descriptive, no test)

| language | n | l1-e5-split-rr50 | l1-e5-center-rr50 | l1-bge-m3-rr50 | l1-qwen3-rr50 |
|---|---|---|---|---|---|
| en | 8 | +0.0125 (8) | +0.1489 (8) | +0.2430 (8) | +0.3365 (8) |
| vi+ | 29 | +0.0048 (19) | +0.0000 (19) | +0.0224 (19) | +0.0081 (19) |
| vi- | 13 | +0.0000 (5) | +0.0000 (5) | +0.0000 (5) | +0.0000 (5) |
