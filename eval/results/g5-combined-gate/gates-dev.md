# g5-combined-gate: gates on dev (system k6-haiku-n20, signal g5-minilm-stage top score)

Answers: `claude-haiku-5-5.vi-k5-low-nothink`; judge: `claude-haiku-5-5.judge-k5-low-nothink`.

## real dev: 50 instances, 5 insufficient; score AUROC 0.889, 95% CI [0.775, 0.977] (bootstrap over queries)

| Gate | Insufficient refused (recall) | 95% Wilson | Sufficient refused | 95% Wilson | Judge calls per query |
|---|---|---|---|---|---|
| score | 4/5 | [0.38, 0.96] | 8/45 | [0.09, 0.31] | 0.00 |
| llm | 3/5 | [0.23, 0.88] | 0/45 | [0.00, 0.08] | 0.00 |
| judge | 3/5 | [0.23, 0.88] | 1/45 | [0.00, 0.12] | 1.00 |
| or | 4/5 | [0.38, 0.96] | 8/45 | [0.09, 0.31] | 0.76 |
| and | 3/5 | [0.23, 0.88] | 1/45 | [0.00, 0.12] | 0.24 |
| band | 3/5 | [0.23, 0.88] | 4/45 | [0.04, 0.21] | 0.32 |
| llm-or-judge | 5/5 | [0.57, 1.00] | 1/45 | [0.00, 0.12] | 0.94 |
| score, sufficient refused capped at 5% in training | 1/5 | [0.04, 0.62] | 3/45 | [0.02, 0.18] | 0.00 |
| or, sufficient refused capped at 5% in training | 3/5 | [0.23, 0.88] | 4/45 | [0.04, 0.21] | 0.92 |
| band, sufficient refused capped at 5% in training | 3/5 | [0.23, 0.88] | 1/45 | [0.00, 0.12] | 0.22 |

Exact McNemar over queries, two-sided (a query counts for the gate that refuses more of its instances):

| A against B | Instances | Queries where A refuses more | Where B refuses more | p |
|---|---|---|---|---|
| judge against llm | insufficient, 5 | 2 | 2 | 1.0000 |
| judge against llm | sufficient, 45 | 1 | 0 | 1.0000 |
| llm-or-judge against llm | insufficient, 5 | 2 | 0 | 0.5000 |
| llm-or-judge against llm | sufficient, 45 | 1 | 0 | 1.0000 |
| judge against judge `claude-haiku-5-5.judge-k5-low` | insufficient, 5 | 1 | 0 | 1.0000 |
| judge against judge `claude-haiku-5-5.judge-k5-low` | sufficient, 45 | 1 | 0 | 1.0000 |

## real dev + leave-relevant-out: 100 instances, 55 insufficient (50 synthetic); score AUROC 0.750, 95% CI [0.690, 0.821] (bootstrap over queries)

| Gate | Insufficient refused (recall) | 95% Wilson | Sufficient refused | 95% Wilson | Judge calls per query |
|---|---|---|---|---|---|
| score | 41/55 | [0.62, 0.84] | 14/45 | [0.20, 0.46] | 0.00 |
| llm | 30/55 | [0.42, 0.67] | 0/45 | [0.00, 0.08] | 0.00 |
| judge | 33/55 | [0.47, 0.72] | 1/45 | [0.00, 0.12] | 1.00 |
| or | 50/55 | [0.80, 0.96] | 14/45 | [0.20, 0.46] | 0.45 |
| and | 24/55 | [0.31, 0.57] | 1/45 | [0.00, 0.12] | 0.55 |
| band | 37/55 | [0.54, 0.78] | 8/45 | [0.09, 0.31] | 0.32 |
| llm-or-judge | 40/55 | [0.60, 0.83] | 1/45 | [0.00, 0.12] | 0.70 |
| score, sufficient refused capped at 5% in training | 15/55 | [0.17, 0.40] | 3/45 | [0.02, 0.18] | 0.00 |
| or, sufficient refused capped at 5% in training | 41/55 | [0.62, 0.84] | 4/45 | [0.04, 0.21] | 0.82 |
| band, sufficient refused capped at 5% in training | 19/55 | [0.23, 0.48] | 1/45 | [0.00, 0.12] | 0.31 |

Exact McNemar over queries, two-sided (a query counts for the gate that refuses more of its instances):

| A against B | Instances | Queries where A refuses more | Where B refuses more | p |
|---|---|---|---|---|
| judge against llm | insufficient, 55 | 9 | 5 | 0.4240 |
| judge against llm | sufficient, 45 | 1 | 0 | 1.0000 |
| llm-or-judge against llm | insufficient, 55 | 9 | 0 | 0.0039 |
| llm-or-judge against llm | sufficient, 45 | 1 | 0 | 1.0000 |
| judge against judge `claude-haiku-5-5.judge-k5-low` | insufficient, 55 | 2 | 17 | 0.0007 |
| judge against judge `claude-haiku-5-5.judge-k5-low` | sufficient, 45 | 1 | 0 | 1.0000 |
