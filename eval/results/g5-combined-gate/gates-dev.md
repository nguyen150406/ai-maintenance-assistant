# g5-combined-gate: gates on dev (system k6-haiku-n20, signal g5-minilm-stage top score)

## real dev: 50 instances, 5 insufficient; score AUROC 0.889

| Gate | Insufficient refused (recall) | 95% Wilson | Sufficient refused | 95% Wilson | Judge calls per query |
|---|---|---|---|---|---|
| score | 4/5 | [0.38, 0.96] | 8/45 | [0.09, 0.31] | 0.00 |
| llm | 3/5 | [0.23, 0.88] | 0/45 | [0.00, 0.08] | 0.00 |
| judge | 3/5 | [0.23, 0.88] | 1/45 | [0.00, 0.12] | 1.00 |
| or | 4/5 | [0.38, 0.96] | 8/45 | [0.09, 0.31] | 0.76 |
| and | 3/5 | [0.23, 0.88] | 1/45 | [0.00, 0.12] | 0.24 |
| band | 3/5 | [0.23, 0.88] | 4/45 | [0.04, 0.21] | 0.32 |

## real dev + leave-relevant-out: 100 instances, 55 insufficient (50 synthetic); score AUROC 0.750

| Gate | Insufficient refused (recall) | 95% Wilson | Sufficient refused | 95% Wilson | Judge calls per query |
|---|---|---|---|---|---|
| score | 41/55 | [0.62, 0.84] | 14/45 | [0.20, 0.46] | 0.00 |
| llm | 30/55 | [0.42, 0.67] | 0/45 | [0.00, 0.08] | 0.00 |
| judge | 33/55 | [0.47, 0.72] | 1/45 | [0.00, 0.12] | 1.00 |
| or | 50/55 | [0.80, 0.96] | 14/45 | [0.20, 0.46] | 0.45 |
| and | 24/55 | [0.31, 0.57] | 1/45 | [0.00, 0.12] | 0.55 |
| band | 37/55 | [0.54, 0.78] | 8/45 | [0.09, 0.31] | 0.32 |
