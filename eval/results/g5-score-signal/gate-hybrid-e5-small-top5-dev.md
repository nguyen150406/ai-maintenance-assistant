# g5-score-signal: can `hybrid-e5-small` tell when its top 5 holds no answer? (dev)

50 instances of 50 queries; sufficient (a grade-2 section in the top 5): 36 (72%); judged@5 1.00. Signal: the top score. AUROC 0.533, 95% CI [0.356, 0.716] (bootstrap over queries).

Answer only when the top score is at least the threshold:

| Threshold (quantile of the score) | Answered | Sufficient among answered | Insufficient refused | Sufficient refused |
|---|---|---|---|---|
| 0.0230 (0%) | 100% | 72% | 0/14 | 0/36 |
| 0.0297 (10%) | 90% | 73% | 2/14 | 3/36 |
| 0.0306 (20%) | 80% | 72% | 3/14 | 7/36 |
| 0.0309 (30%) | 70% | 74% | 5/14 | 10/36 |
| 0.0315 (40%) | 60% | 70% | 5/14 | 15/36 |
| 0.0320 (50%) | 52% | 73% | 7/14 | 17/36 |
