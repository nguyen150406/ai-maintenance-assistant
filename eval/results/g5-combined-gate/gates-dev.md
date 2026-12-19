# g5-combined-gate: refusal gates on dev (context: top 5 of `k6-haiku-n20`, score: top of `g5-minilm-stage`)

Answers `vi-k5-low-nothink`, judge `judge-k5-low-nothink` (thinking off) and `judge-k5-low` (adaptive thinking), model `claude-haiku-5-5`. Intervals: 95% Wilson over instances. Thresholds: leave one query out. Latency is not official (shared laptop, runs in parallel).

| Call | Prompt tokens | Output tokens | USD per call | p50 ms | p95 ms |
|---|---|---|---|---|---|
| llm | 2444 | 599 | 0.00054 | 3305/2642 | 5152/4103 |
| judge-off | 2153 | 12 | 0.00022 | 622/634 | 1020/1029 |
| judge-adaptive | 2154 | 177 | 0.00030 | 1161/1510 | 2434/2634 |

p50 and p95: real list / leave-relevant-out list. Leave-relevant-out lists with the real top 5 (it holds no section graded 1 or 2), counted once, as real: 3.

## Real dev: 50 instances of 50 queries, 5 insufficient (0 synthetic); score AUROC 0.889, 95% CI [0.775, 0.977] (bootstrap over queries)

| Gate | Insufficient refused | 95% CI | Sufficient refused | 95% CI | Judge calls per query | Extra USD per 1,000 queries |
|---|---|---|---|---|---|---|
| (a) score | 4/5 | [0.38, 0.96] | 8/45 | [0.09, 0.31] | 0.00 | 0.00 |
| (b) LLM `[NO_ANSWER]` | 3/5 | [0.23, 0.88] | 0/45 | [0.00, 0.08] | 0.00 | 0.00 |
| (c) judge, thinking off | 3/5 | [0.23, 0.88] | 1/45 | [0.00, 0.12] | 1.00 | 0.23 |
| (c) judge, adaptive thinking | 2/5 | [0.12, 0.77] | 0/45 | [0.00, 0.08] | 1.00 | 0.30 |
| (d) score OR judge, thinking off | 4/5 | [0.38, 0.96] | 8/45 | [0.09, 0.31] | 0.76 | 0.17 |
| (d) score OR judge, adaptive thinking | 4/5 | [0.38, 0.96] | 8/45 | [0.09, 0.31] | 0.76 | 0.23 |
| (e) score AND judge, thinking off | 3/5 | [0.23, 0.88] | 1/45 | [0.00, 0.12] | 0.24 | 0.06 |
| (e) score AND judge, adaptive thinking | 2/5 | [0.12, 0.77] | 0/45 | [0.00, 0.08] | 0.24 | 0.07 |
| (f) score, judge in the band, thinking off | 3/5 | [0.23, 0.88] | 4/45 | [0.04, 0.21] | 0.32 | 0.07 |
| (f) score, judge in the band, adaptive thinking | 2/5 | [0.12, 0.77] | 3/45 | [0.02, 0.18] | 0.32 | 0.10 |
| (g) LLM OR judge, thinking off | 5/5 | [0.57, 1.00] | 1/45 | [0.00, 0.12] | 0.94 | 0.22 |
| (g) LLM OR judge, adaptive thinking | 4/5 | [0.38, 0.96] | 0/45 | [0.00, 0.08] | 0.94 | 0.28 |
| (a) score, capped at 5% | 1/5 | [0.04, 0.62] | 3/45 | [0.02, 0.18] | 0.00 | 0.00 |
| (d) score OR judge, thinking off, capped at 5% | 3/5 | [0.23, 0.88] | 4/45 | [0.04, 0.21] | 0.92 | 0.21 |
| (d) score OR judge, adaptive thinking, capped at 5% | 2/5 | [0.12, 0.77] | 3/45 | [0.02, 0.18] | 0.92 | 0.28 |
| (f) score, judge in the band, thinking off, capped at 5% | 3/5 | [0.23, 0.88] | 1/45 | [0.00, 0.12] | 0.22 | 0.05 |
| (f) score, judge in the band, adaptive thinking, capped at 5% | 2/5 | [0.12, 0.77] | 0/45 | [0.00, 0.08] | 0.22 | 0.07 |
| (b) LLM `[NO_ANSWER]`, second run | 3/5 | [0.23, 0.88] | 0/45 | [0.00, 0.08] | 0.00 | 0.00 |
| (c) judge, adaptive thinking, second run | 2/5 | [0.12, 0.77] | 0/45 | [0.00, 0.08] | 1.00 | 0.30 |
| (g) LLM OR judge, adaptive thinking, second run | 3/5 | [0.23, 0.88] | 0/45 | [0.00, 0.08] | 0.94 | 0.28 |

Exact McNemar over queries, two-sided (a query counts for the gate that refuses more of its instances); Holm over the tests of this table. "Changed" = instances with a different decision.

| A against B | Instances | Changed | Queries where A refuses more | Where B refuses more | p | p, Holm |
|---|---|---|---|---|---|---|
| (c) judge, thinking off against (b) LLM `[NO_ANSWER]` | insufficient, 5 | 4 | 2 | 2 | 1.0000 | 1.0000 |
| (c) judge, thinking off against (b) LLM `[NO_ANSWER]` | sufficient, 45 | 1 | 1 | 0 | 1.0000 | 1.0000 |
| (c) judge, adaptive thinking against (b) LLM `[NO_ANSWER]` | insufficient, 5 | 3 | 1 | 2 | 1.0000 | 1.0000 |
| (c) judge, adaptive thinking against (b) LLM `[NO_ANSWER]` | sufficient, 45 | 0 | 0 | 0 | 1.0000 | 1.0000 |
| (g) LLM OR judge, thinking off against (b) LLM `[NO_ANSWER]` | insufficient, 5 | 2 | 2 | 0 | 0.5000 | 1.0000 |
| (g) LLM OR judge, thinking off against (b) LLM `[NO_ANSWER]` | sufficient, 45 | 1 | 1 | 0 | 1.0000 | 1.0000 |
| (g) LLM OR judge, adaptive thinking against (b) LLM `[NO_ANSWER]` | insufficient, 5 | 1 | 1 | 0 | 1.0000 | 1.0000 |
| (g) LLM OR judge, adaptive thinking against (b) LLM `[NO_ANSWER]` | sufficient, 45 | 0 | 0 | 0 | 1.0000 | 1.0000 |
| (c) judge, adaptive thinking against (c) judge, thinking off | insufficient, 5 | 1 | 0 | 1 | 1.0000 | 1.0000 |
| (c) judge, adaptive thinking against (c) judge, thinking off | sufficient, 45 | 1 | 0 | 1 | 1.0000 | 1.0000 |
| (b) LLM `[NO_ANSWER]` against (b) LLM `[NO_ANSWER]`, second run | insufficient, 5 | 2 | 1 | 1 | 1.0000 | 1.0000 |
| (b) LLM `[NO_ANSWER]` against (b) LLM `[NO_ANSWER]`, second run | sufficient, 45 | 0 | 0 | 0 | 1.0000 | 1.0000 |
| (c) judge, adaptive thinking against (c) judge, adaptive thinking, second run | insufficient, 5 | 0 | 0 | 0 | 1.0000 | 1.0000 |
| (c) judge, adaptive thinking against (c) judge, adaptive thinking, second run | sufficient, 45 | 0 | 0 | 0 | 1.0000 | 1.0000 |
| (g) LLM OR judge, adaptive thinking against (g) LLM OR judge, adaptive thinking, second run | insufficient, 5 | 1 | 1 | 0 | 1.0000 | 1.0000 |
| (g) LLM OR judge, adaptive thinking against (g) LLM OR judge, adaptive thinking, second run | sufficient, 45 | 0 | 0 | 0 | 1.0000 | 1.0000 |

The 5 insufficient real queries (R = refuses or says insufficient; threshold: the held-out cut of (a)):

| Query | Grades of the top 5 | Top score | Threshold | llm | judge-off | judge-adaptive | llm-r2 | judge-adaptive-r2 |
|---|---|---|---|---|---|---|---|---|
| q-dev-018 | 0 0 0 0 0 | 0.16 | -0.19 | R | . | . | R | . |
| q-dev-020 | 0 0 0 0 0 | -0.38 | 0.36 | R | . | . | . | . |
| q-dev-022 | 1 1 1 0 0 | -0.65 | 0.36 | . | R | . | . | . |
| q-dev-031 | 0 0 0 0 0 | -5.31 | 0.36 | R | R | R | R | R |
| q-dev-047 | 1 1 1 0 0 | -1.50 | 0.36 | . | R | R | R | R |

## Real dev + leave-relevant-out: 97 instances of 50 queries, 52 insufficient (47 synthetic); score AUROC 0.742, 95% CI [0.685, 0.810] (bootstrap over queries)

| Gate | Insufficient refused | 95% CI | Sufficient refused | 95% CI | Judge calls per query | Extra USD per 1,000 queries |
|---|---|---|---|---|---|---|
| (a) score | 38/52 | [0.60, 0.83] | 14/45 | [0.20, 0.46] | 0.00 | 0.00 |
| (b) LLM `[NO_ANSWER]` | 27/52 | [0.39, 0.65] | 0/45 | [0.00, 0.08] | 0.00 | 0.00 |
| (c) judge, thinking off | 32/52 | [0.48, 0.74] | 1/45 | [0.00, 0.12] | 1.00 | 0.22 |
| (c) judge, adaptive thinking | 47/52 | [0.79, 0.96] | 0/45 | [0.00, 0.08] | 1.00 | 0.30 |
| (d) score OR judge, thinking off | 47/52 | [0.79, 0.96] | 14/45 | [0.20, 0.46] | 0.46 | 0.10 |
| (d) score OR judge, adaptive thinking | 52/52 | [0.93, 1.00] | 14/45 | [0.20, 0.46] | 0.46 | 0.14 |
| (e) score AND judge, thinking off | 23/52 | [0.32, 0.58] | 1/45 | [0.00, 0.12] | 0.54 | 0.12 |
| (e) score AND judge, adaptive thinking | 33/52 | [0.50, 0.75] | 0/45 | [0.00, 0.08] | 0.54 | 0.16 |
| (f) score, judge in the band, thinking off | 35/52 | [0.54, 0.78] | 8/45 | [0.09, 0.31] | 0.32 | 0.07 |
| (f) score, judge in the band, adaptive thinking | 39/52 | [0.62, 0.85] | 8/45 | [0.09, 0.31] | 0.32 | 0.10 |
| (g) LLM OR judge, thinking off | 37/52 | [0.58, 0.82] | 1/45 | [0.00, 0.12] | 0.72 | 0.16 |
| (g) LLM OR judge, adaptive thinking | 50/52 | [0.87, 0.99] | 0/45 | [0.00, 0.08] | 0.72 | 0.22 |
| (a) score, capped at 5% | 14/52 | [0.17, 0.40] | 3/45 | [0.02, 0.18] | 0.00 | 0.00 |
| (d) score OR judge, thinking off, capped at 5% | 40/52 | [0.64, 0.86] | 4/45 | [0.04, 0.21] | 0.82 | 0.18 |
| (d) score OR judge, adaptive thinking, capped at 5% | 48/52 | [0.82, 0.97] | 3/45 | [0.02, 0.18] | 0.82 | 0.25 |
| (f) score, judge in the band, thinking off, capped at 5% | 18/52 | [0.23, 0.48] | 1/45 | [0.00, 0.12] | 0.30 | 0.07 |
| (f) score, judge in the band, adaptive thinking, capped at 5% | 21/52 | [0.28, 0.54] | 0/45 | [0.00, 0.08] | 0.30 | 0.09 |
| (b) LLM `[NO_ANSWER]`, second run | 29/52 | [0.42, 0.68] | 0/45 | [0.00, 0.08] | 0.00 | 0.00 |
| (c) judge, adaptive thinking, second run | 46/52 | [0.77, 0.95] | 0/45 | [0.00, 0.08] | 1.00 | 0.30 |
| (g) LLM OR judge, adaptive thinking, second run | 49/52 | [0.84, 0.98] | 0/45 | [0.00, 0.08] | 0.70 | 0.21 |

Exact McNemar over queries, two-sided (a query counts for the gate that refuses more of its instances); Holm over the tests of this table. "Changed" = instances with a different decision.

| A against B | Instances | Changed | Queries where A refuses more | Where B refuses more | p | p, Holm |
|---|---|---|---|---|---|---|
| (c) judge, thinking off against (b) LLM `[NO_ANSWER]` | insufficient, 52 | 15 | 9 | 5 | 0.4240 | 1.0000 |
| (c) judge, thinking off against (b) LLM `[NO_ANSWER]` | sufficient, 45 | 1 | 1 | 0 | 1.0000 | 1.0000 |
| (c) judge, adaptive thinking against (b) LLM `[NO_ANSWER]` | insufficient, 52 | 26 | 22 | 3 | 0.0002 | 0.0023 |
| (c) judge, adaptive thinking against (b) LLM `[NO_ANSWER]` | sufficient, 45 | 0 | 0 | 0 | 1.0000 | 1.0000 |
| (g) LLM OR judge, thinking off against (b) LLM `[NO_ANSWER]` | insufficient, 52 | 10 | 9 | 0 | 0.0039 | 0.0508 |
| (g) LLM OR judge, thinking off against (b) LLM `[NO_ANSWER]` | sufficient, 45 | 1 | 1 | 0 | 1.0000 | 1.0000 |
| (g) LLM OR judge, adaptive thinking against (b) LLM `[NO_ANSWER]` | insufficient, 52 | 23 | 22 | 0 | < 0.0001 | < 0.0001 |
| (g) LLM OR judge, adaptive thinking against (b) LLM `[NO_ANSWER]` | sufficient, 45 | 0 | 0 | 0 | 1.0000 | 1.0000 |
| (c) judge, adaptive thinking against (c) judge, thinking off | insufficient, 52 | 19 | 17 | 2 | 0.0007 | 0.0102 |
| (c) judge, adaptive thinking against (c) judge, thinking off | sufficient, 45 | 1 | 0 | 1 | 1.0000 | 1.0000 |
| (b) LLM `[NO_ANSWER]` against (b) LLM `[NO_ANSWER]`, second run | insufficient, 52 | 6 | 2 | 3 | 1.0000 | 1.0000 |
| (b) LLM `[NO_ANSWER]` against (b) LLM `[NO_ANSWER]`, second run | sufficient, 45 | 0 | 0 | 0 | 1.0000 | 1.0000 |
| (c) judge, adaptive thinking against (c) judge, adaptive thinking, second run | insufficient, 52 | 1 | 1 | 0 | 1.0000 | 1.0000 |
| (c) judge, adaptive thinking against (c) judge, adaptive thinking, second run | sufficient, 45 | 0 | 0 | 0 | 1.0000 | 1.0000 |
| (g) LLM OR judge, adaptive thinking against (g) LLM OR judge, adaptive thinking, second run | insufficient, 52 | 1 | 1 | 0 | 1.0000 | 1.0000 |
| (g) LLM OR judge, adaptive thinking against (g) LLM OR judge, adaptive thinking, second run | sufficient, 45 | 0 | 0 | 0 | 1.0000 | 1.0000 |
