# g5-combined-gate: refusal gates on dev, nodiac (context: top 5 of `k6-haiku-n20`, score: top of `g5-minilm-stage`)

Answers `vi-k5-low-nothink`, judge `judge-k5-low-nothink` (thinking off) and `judge-k5-low` (adaptive thinking), model `claude-haiku-5-5`. Intervals: 95% Wilson over instances. Thresholds: leave one query out. Latency is not official (shared laptop, runs in parallel).

| Call | Prompt tokens | Output tokens | USD per call | p50 ms | p95 ms |
|---|---|---|---|---|---|
| llm | 2544 | 609 | 0.00056 | 3386/2856 | 4652/4153 |
| judge-off | 2253 | 12 | 0.00023 | 607/628 | 1551/1110 |
| judge-adaptive | 2254 | 209 | 0.00033 | 1296/1757 | 2791/3937 |

p50 and p95: real list / leave-relevant-out list. Leave-relevant-out lists with the real top 5 (it holds no section graded 1 or 2), counted once, as real: 1.

## Real dev, nodiac: 29 instances of 29 queries, 3 insufficient (0 synthetic); score AUROC 0.846, 95% CI [0.678, 1.000] (bootstrap over queries)

| Gate | Insufficient refused | 95% CI | Sufficient refused | 95% CI | Judge calls per query | Extra USD per 1,000 queries |
|---|---|---|---|---|---|---|
| (a) score | 2/3 | [0.21, 0.94] | 7/26 | [0.14, 0.46] | 0.00 | 0.00 |
| (b) LLM `[NO_ANSWER]` | 0/3 | [0.00, 0.56] | 0/26 | [0.00, 0.13] | 0.00 | 0.00 |
| (c) judge, thinking off | 1/3 | [0.06, 0.79] | 0/26 | [0.00, 0.13] | 1.00 | 0.24 |
| (c) judge, adaptive thinking | 1/3 | [0.06, 0.79] | 0/26 | [0.00, 0.13] | 1.00 | 0.30 |
| (d) score OR judge, thinking off | 2/3 | [0.21, 0.94] | 7/26 | [0.14, 0.46] | 0.69 | 0.16 |
| (d) score OR judge, adaptive thinking | 2/3 | [0.21, 0.94] | 7/26 | [0.14, 0.46] | 0.69 | 0.21 |
| (e) score AND judge, thinking off | 1/3 | [0.06, 0.79] | 0/26 | [0.00, 0.13] | 0.31 | 0.07 |
| (e) score AND judge, adaptive thinking | 1/3 | [0.06, 0.79] | 0/26 | [0.00, 0.13] | 0.31 | 0.09 |
| (f) score, judge in the band, thinking off | 1/3 | [0.06, 0.79] | 3/26 | [0.04, 0.29] | 0.34 | 0.08 |
| (f) score, judge in the band, adaptive thinking | 1/3 | [0.06, 0.79] | 3/26 | [0.04, 0.29] | 0.34 | 0.10 |
| (g) LLM OR judge, thinking off | 1/3 | [0.06, 0.79] | 0/26 | [0.00, 0.13] | 1.00 | 0.24 |
| (g) LLM OR judge, adaptive thinking | 1/3 | [0.06, 0.79] | 0/26 | [0.00, 0.13] | 1.00 | 0.30 |
| (a) score, capped at 5% | 0/3 | [0.00, 0.56] | 2/26 | [0.02, 0.24] | 0.00 | 0.00 |
| (d) score OR judge, thinking off, capped at 5% | 1/3 | [0.06, 0.79] | 2/26 | [0.02, 0.24] | 0.93 | 0.22 |
| (d) score OR judge, adaptive thinking, capped at 5% | 1/3 | [0.06, 0.79] | 2/26 | [0.02, 0.24] | 0.93 | 0.28 |
| (f) score, judge in the band, thinking off, capped at 5% | 1/3 | [0.06, 0.79] | 0/26 | [0.00, 0.13] | 0.21 | 0.05 |
| (f) score, judge in the band, adaptive thinking, capped at 5% | 1/3 | [0.06, 0.79] | 0/26 | [0.00, 0.13] | 0.21 | 0.06 |

Exact McNemar over queries, two-sided (a query counts for the gate that refuses more of its instances); Holm over the tests of this table. "Changed" = instances with a different decision.

| A against B | Instances | Changed | Queries where A refuses more | Where B refuses more | p | p, Holm |
|---|---|---|---|---|---|---|
| (c) judge, thinking off against (b) LLM `[NO_ANSWER]` | insufficient, 3 | 1 | 1 | 0 | 1.0000 | 1.0000 |
| (c) judge, thinking off against (b) LLM `[NO_ANSWER]` | sufficient, 26 | 0 | 0 | 0 | 1.0000 | 1.0000 |
| (c) judge, adaptive thinking against (b) LLM `[NO_ANSWER]` | insufficient, 3 | 1 | 1 | 0 | 1.0000 | 1.0000 |
| (c) judge, adaptive thinking against (b) LLM `[NO_ANSWER]` | sufficient, 26 | 0 | 0 | 0 | 1.0000 | 1.0000 |
| (g) LLM OR judge, thinking off against (b) LLM `[NO_ANSWER]` | insufficient, 3 | 1 | 1 | 0 | 1.0000 | 1.0000 |
| (g) LLM OR judge, thinking off against (b) LLM `[NO_ANSWER]` | sufficient, 26 | 0 | 0 | 0 | 1.0000 | 1.0000 |
| (g) LLM OR judge, adaptive thinking against (b) LLM `[NO_ANSWER]` | insufficient, 3 | 1 | 1 | 0 | 1.0000 | 1.0000 |
| (g) LLM OR judge, adaptive thinking against (b) LLM `[NO_ANSWER]` | sufficient, 26 | 0 | 0 | 0 | 1.0000 | 1.0000 |
| (c) judge, adaptive thinking against (c) judge, thinking off | insufficient, 3 | 0 | 0 | 0 | 1.0000 | 1.0000 |
| (c) judge, adaptive thinking against (c) judge, thinking off | sufficient, 26 | 0 | 0 | 0 | 1.0000 | 1.0000 |

The 3 insufficient real queries (R = refuses or says insufficient; threshold: the held-out cut of (a)):

| Query | Grades of the top 5 | Top score | Threshold | llm | judge-off | judge-adaptive |
|---|---|---|---|---|---|---|
| q-dev-018 | 1 0 0 0 0 | -2.93 | -0.32 | . | R | R |
| q-dev-020 | 0 0 0 0 0 | -0.38 | -0.57 | . | . | . |
| q-dev-022 | 0 0 1 1 1 | -0.67 | -0.32 | . | . | . |

## Real dev, nodiac + leave-relevant-out: 57 instances of 29 queries, 31 insufficient (28 synthetic); score AUROC 0.699, 95% CI [0.616, 0.789] (bootstrap over queries)

| Gate | Insufficient refused | 95% CI | Sufficient refused | 95% CI | Judge calls per query | Extra USD per 1,000 queries |
|---|---|---|---|---|---|---|
| (a) score | 25/31 | [0.64, 0.91] | 13/26 | [0.32, 0.68] | 0.00 | 0.00 |
| (b) LLM `[NO_ANSWER]` | 10/31 | [0.19, 0.50] | 0/26 | [0.00, 0.13] | 0.00 | 0.00 |
| (c) judge, thinking off | 11/31 | [0.21, 0.53] | 0/26 | [0.00, 0.13] | 1.00 | 0.23 |
| (c) judge, adaptive thinking | 26/31 | [0.67, 0.93] | 0/26 | [0.00, 0.13] | 1.00 | 0.33 |
| (d) score OR judge, thinking off | 27/31 | [0.71, 0.95] | 13/26 | [0.32, 0.68] | 0.33 | 0.08 |
| (d) score OR judge, adaptive thinking | 31/31 | [0.89, 1.00] | 13/26 | [0.32, 0.68] | 0.33 | 0.11 |
| (e) score AND judge, thinking off | 9/31 | [0.16, 0.47] | 0/26 | [0.00, 0.13] | 0.67 | 0.15 |
| (e) score AND judge, adaptive thinking | 20/31 | [0.47, 0.79] | 0/26 | [0.00, 0.13] | 0.67 | 0.22 |
| (f) score, judge in the band, thinking off | 20/31 | [0.47, 0.79] | 9/26 | [0.19, 0.54] | 0.23 | 0.05 |
| (f) score, judge in the band, adaptive thinking | 27/31 | [0.71, 0.95] | 9/26 | [0.19, 0.54] | 0.23 | 0.08 |
| (g) LLM OR judge, thinking off | 14/31 | [0.29, 0.62] | 0/26 | [0.00, 0.13] | 0.82 | 0.19 |
| (g) LLM OR judge, adaptive thinking | 27/31 | [0.71, 0.95] | 0/26 | [0.00, 0.13] | 0.82 | 0.27 |
| (a) score, capped at 5% | 3/31 | [0.03, 0.25] | 2/26 | [0.02, 0.24] | 0.00 | 0.00 |
| (d) score OR judge, thinking off, capped at 5% | 12/31 | [0.24, 0.56] | 2/26 | [0.02, 0.24] | 0.91 | 0.21 |
| (d) score OR judge, adaptive thinking, capped at 5% | 26/31 | [0.67, 0.93] | 2/26 | [0.02, 0.24] | 0.91 | 0.30 |
| (f) score, judge in the band, thinking off, capped at 5% | 5/31 | [0.07, 0.33] | 0/26 | [0.00, 0.13] | 0.21 | 0.05 |
| (f) score, judge in the band, adaptive thinking, capped at 5% | 9/31 | [0.16, 0.47] | 0/26 | [0.00, 0.13] | 0.21 | 0.07 |

Exact McNemar over queries, two-sided (a query counts for the gate that refuses more of its instances); Holm over the tests of this table. "Changed" = instances with a different decision.

| A against B | Instances | Changed | Queries where A refuses more | Where B refuses more | p | p, Holm |
|---|---|---|---|---|---|---|
| (c) judge, thinking off against (b) LLM `[NO_ANSWER]` | insufficient, 31 | 7 | 4 | 3 | 1.0000 | 1.0000 |
| (c) judge, thinking off against (b) LLM `[NO_ANSWER]` | sufficient, 26 | 0 | 0 | 0 | 1.0000 | 1.0000 |
| (c) judge, adaptive thinking against (b) LLM `[NO_ANSWER]` | insufficient, 31 | 18 | 16 | 1 | 0.0003 | 0.0025 |
| (c) judge, adaptive thinking against (b) LLM `[NO_ANSWER]` | sufficient, 26 | 0 | 0 | 0 | 1.0000 | 1.0000 |
| (g) LLM OR judge, thinking off against (b) LLM `[NO_ANSWER]` | insufficient, 31 | 4 | 4 | 0 | 0.1250 | 0.8750 |
| (g) LLM OR judge, thinking off against (b) LLM `[NO_ANSWER]` | sufficient, 26 | 0 | 0 | 0 | 1.0000 | 1.0000 |
| (g) LLM OR judge, adaptive thinking against (b) LLM `[NO_ANSWER]` | insufficient, 31 | 17 | 16 | 0 | < 0.0001 | 0.0003 |
| (g) LLM OR judge, adaptive thinking against (b) LLM `[NO_ANSWER]` | sufficient, 26 | 0 | 0 | 0 | 1.0000 | 1.0000 |
| (c) judge, adaptive thinking against (c) judge, thinking off | insufficient, 31 | 17 | 16 | 1 | 0.0003 | 0.0025 |
| (c) judge, adaptive thinking against (c) judge, thinking off | sufficient, 26 | 0 | 0 | 0 | 1.0000 | 1.0000 |
