# g5-combined-gate: gates on dev (system k6-haiku-n20, signal g5-minilm-stage top score)

Answers: `claude-haiku-5-5.vi-k5-low-nothink`; judge: `claude-haiku-5-5.judge-k5-low`.

## real dev: 50 instances, 5 insufficient; score AUROC 0.889, 95% CI [0.775, 0.977] (bootstrap over queries)

| Gate | Insufficient refused (recall) | 95% Wilson | Sufficient refused | 95% Wilson | Judge calls per query |
|---|---|---|---|---|---|
| score | 4/5 | [0.38, 0.96] | 8/45 | [0.09, 0.31] | 0.00 |
| llm | 3/5 | [0.23, 0.88] | 0/45 | [0.00, 0.08] | 0.00 |
| judge | 2/5 | [0.12, 0.77] | 0/45 | [0.00, 0.08] | 1.00 |
| or | 4/5 | [0.38, 0.96] | 8/45 | [0.09, 0.31] | 0.76 |
| and | 2/5 | [0.12, 0.77] | 0/45 | [0.00, 0.08] | 0.24 |
| band | 2/5 | [0.12, 0.77] | 3/45 | [0.02, 0.18] | 0.32 |
| llm-or-judge | 4/5 | [0.38, 0.96] | 0/45 | [0.00, 0.08] | 0.94 |
| score, sufficient refused capped at 5% in training | 1/5 | [0.04, 0.62] | 3/45 | [0.02, 0.18] | 0.00 |
| or, sufficient refused capped at 5% in training | 2/5 | [0.12, 0.77] | 3/45 | [0.02, 0.18] | 0.92 |
| band, sufficient refused capped at 5% in training | 2/5 | [0.12, 0.77] | 0/45 | [0.00, 0.08] | 0.22 |

Exact McNemar over queries, two-sided (a query counts for the gate that refuses more of its instances):

| A against B | Instances | Queries where A refuses more | Where B refuses more | p |
|---|---|---|---|---|
| judge against llm | insufficient, 5 | 1 | 2 | 1.0000 |
| judge against llm | sufficient, 45 | 0 | 0 | 1.0000 |
| llm-or-judge against llm | insufficient, 5 | 1 | 0 | 1.0000 |
| llm-or-judge against llm | sufficient, 45 | 0 | 0 | 1.0000 |
| judge against judge `claude-haiku-5-5.judge-k5-low-nothink` | insufficient, 5 | 0 | 1 | 1.0000 |
| judge against judge `claude-haiku-5-5.judge-k5-low-nothink` | sufficient, 45 | 0 | 1 | 1.0000 |

## real dev + leave-relevant-out: 100 instances, 55 insufficient (50 synthetic); score AUROC 0.750, 95% CI [0.690, 0.821] (bootstrap over queries)

| Gate | Insufficient refused (recall) | 95% Wilson | Sufficient refused | 95% Wilson | Judge calls per query |
|---|---|---|---|---|---|
| score | 41/55 | [0.62, 0.84] | 14/45 | [0.20, 0.46] | 0.00 |
| llm | 30/55 | [0.42, 0.67] | 0/45 | [0.00, 0.08] | 0.00 |
| judge | 48/55 | [0.76, 0.94] | 0/45 | [0.00, 0.08] | 1.00 |
| or | 55/55 | [0.93, 1.00] | 14/45 | [0.20, 0.46] | 0.45 |
| and | 34/55 | [0.49, 0.73] | 0/45 | [0.00, 0.08] | 0.55 |
| band | 41/55 | [0.62, 0.84] | 8/45 | [0.09, 0.31] | 0.32 |
| llm-or-judge | 53/55 | [0.88, 0.99] | 0/45 | [0.00, 0.08] | 0.70 |
| score, sufficient refused capped at 5% in training | 15/55 | [0.17, 0.40] | 3/45 | [0.02, 0.18] | 0.00 |
| or, sufficient refused capped at 5% in training | 49/55 | [0.78, 0.95] | 3/45 | [0.02, 0.18] | 0.82 |
| band, sufficient refused capped at 5% in training | 22/55 | [0.28, 0.53] | 0/45 | [0.00, 0.08] | 0.31 |

Exact McNemar over queries, two-sided (a query counts for the gate that refuses more of its instances):

| A against B | Instances | Queries where A refuses more | Where B refuses more | p |
|---|---|---|---|---|
| judge against llm | insufficient, 55 | 22 | 3 | 0.0002 |
| judge against llm | sufficient, 45 | 0 | 0 | 1.0000 |
| llm-or-judge against llm | insufficient, 55 | 22 | 0 | 0.0000 |
| llm-or-judge against llm | sufficient, 45 | 0 | 0 | 1.0000 |
| judge against judge `claude-haiku-5-5.judge-k5-low-nothink` | insufficient, 55 | 17 | 2 | 0.0007 |
| judge against judge `claude-haiku-5-5.judge-k5-low-nothink` | sufficient, 45 | 0 | 1 | 1.0000 |
