# g5-score-signal: can `hybrid-e5-small` tell when its top 5 holds no answer? (dev, nodiac)

79 instances of 50 queries; sufficient (a grade-2 section in the top 5): 58 (73%); judged@5 1.00. Signal: the top score. AUROC 0.542, 95% CI [0.376, 0.716] (bootstrap over queries).

Answer only when the top score is at least the threshold:

| Threshold (quantile of the score) | Answered | Sufficient among answered | Insufficient refused | Sufficient refused |
|---|---|---|---|---|
| 0.0188 (0%) | 100% | 73% | 0/21 | 0/58 |
| 0.0263 (10%) | 90% | 76% | 4/21 | 4/58 |
| 0.0291 (20%) | 80% | 76% | 6/21 | 10/58 |
| 0.0299 (30%) | 70% | 73% | 6/21 | 18/58 |
| 0.0307 (40%) | 59% | 74% | 9/21 | 23/58 |
| 0.0313 (50%) | 51% | 72% | 10/21 | 29/58 |
