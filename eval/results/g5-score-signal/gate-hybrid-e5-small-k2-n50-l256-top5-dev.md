# g5-score-signal: can `hybrid-e5-small-k2-n50-l256` tell when its top 5 holds no answer? (dev)

50 instances of 50 queries; sufficient (a grade-2 section in the top 5): 38 (76%); judged@5 1.00. Signal: the top score. AUROC 0.814, 95% CI [0.655, 0.937] (bootstrap over queries).

Answer only when the top score is at least the threshold:

| Threshold (quantile of the score) | Answered | Sufficient among answered | Insufficient refused | Sufficient refused |
|---|---|---|---|---|
| 0.0001 (0%) | 100% | 76% | 0/12 | 0/38 |
| 0.0228 (10%) | 90% | 80% | 3/12 | 2/38 |
| 0.0799 (20%) | 80% | 88% | 7/12 | 3/38 |
| 0.3340 (30%) | 70% | 89% | 8/12 | 7/38 |
| 0.5176 (40%) | 60% | 90% | 9/12 | 11/38 |
| 0.7532 (50%) | 50% | 96% | 11/12 | 14/38 |
