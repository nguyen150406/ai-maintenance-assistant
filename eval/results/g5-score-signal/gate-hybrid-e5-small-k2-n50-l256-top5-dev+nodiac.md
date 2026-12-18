# g5-score-signal: can `hybrid-e5-small-k2-n50-l256` tell when its top 5 holds no answer? (dev, nodiac)

79 instances of 50 queries; sufficient (a grade-2 section in the top 5): 57 (72%); judged@5 1.00. Signal: the top score. AUROC 0.803, 95% CI [0.689, 0.905] (bootstrap over queries).

Answer only when the top score is at least the threshold:

| Threshold (quantile of the score) | Answered | Sufficient among answered | Insufficient refused | Sufficient refused |
|---|---|---|---|---|
| 0.0000 (0%) | 100% | 72% | 0/22 | 0/57 |
| 0.0008 (10%) | 90% | 80% | 8/22 | 0/57 |
| 0.0181 (20%) | 80% | 83% | 11/22 | 5/57 |
| 0.0445 (30%) | 70% | 84% | 13/22 | 11/57 |
| 0.0870 (40%) | 59% | 87% | 16/22 | 16/57 |
| 0.3395 (50%) | 51% | 88% | 17/22 | 22/57 |
