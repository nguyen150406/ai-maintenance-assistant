# g5-score-signal: can `k3-minilm-n50` tell when its top 5 holds no answer? (dev)

50 instances of 50 queries; sufficient (a grade-2 section in the top 5): 35 (70%); judged@5 1.00. Signal: the top score. AUROC 0.733, 95% CI [0.570, 0.866] (bootstrap over queries).

Answer only when the top score is at least the threshold:

| Threshold (quantile of the score) | Answered | Sufficient among answered | Insufficient refused | Sufficient refused |
|---|---|---|---|---|
| -5.4692 (0%) | 100% | 70% | 0/15 | 0/35 |
| -2.7343 (10%) | 90% | 73% | 3/15 | 2/35 |
| -1.0170 (20%) | 80% | 75% | 5/15 | 5/35 |
| -0.2566 (30%) | 70% | 80% | 8/15 | 7/35 |
| 0.4339 (40%) | 60% | 83% | 10/15 | 10/35 |
| 1.5838 (50%) | 50% | 84% | 11/15 | 14/35 |
