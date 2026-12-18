# g5-score-signal: can `k3-minilm-n50-bigram` tell when its top 5 holds no answer? (dev, nodiac)

79 instances of 50 queries; sufficient (a grade-2 section in the top 5): 62 (78%); judged@5 1.00. Signal: the top score. AUROC 0.710, 95% CI [0.537, 0.860] (bootstrap over queries).

Answer only when the top score is at least the threshold:

| Threshold (quantile of the score) | Answered | Sufficient among answered | Insufficient refused | Sufficient refused |
|---|---|---|---|---|
| -5.3079 (0%) | 100% | 78% | 0/17 | 0/62 |
| -1.8222 (10%) | 90% | 83% | 5/17 | 3/62 |
| -0.7080 (20%) | 80% | 81% | 5/17 | 11/62 |
| 0.1998 (30%) | 70% | 89% | 11/17 | 13/62 |
| 1.9077 (40%) | 59% | 87% | 11/17 | 21/62 |
| 2.4619 (50%) | 51% | 85% | 11/17 | 28/62 |
