# g5-score-signal: can `k3-minilm-n50` tell when its top 5 holds no answer? (dev, nodiac)

79 instances of 50 queries; sufficient (a grade-2 section in the top 5): 52 (66%); judged@5 1.00. Signal: the top score. AUROC 0.759, 95% CI [0.648, 0.855] (bootstrap over queries).

Answer only when the top score is at least the threshold:

| Threshold (quantile of the score) | Answered | Sufficient among answered | Insufficient refused | Sufficient refused |
|---|---|---|---|---|
| -5.4692 (0%) | 100% | 66% | 0/27 | 0/52 |
| -2.9617 (10%) | 90% | 69% | 5/27 | 3/52 |
| -2.1405 (20%) | 80% | 73% | 10/27 | 6/52 |
| -1.1733 (30%) | 70% | 76% | 14/27 | 10/52 |
| -0.4457 (40%) | 59% | 81% | 18/27 | 14/52 |
| 0.0076 (50%) | 51% | 85% | 21/27 | 18/52 |
