# g5-score-signal: can `k3-minilm-n50-bigram` tell when its top 5 holds no answer? (dev)

50 instances of 50 queries; sufficient (a grade-2 section in the top 5): 39 (78%); judged@5 1.00. Signal: the top score. AUROC 0.664, 95% CI [0.493, 0.827] (bootstrap over queries).

Answer only when the top score is at least the threshold:

| Threshold (quantile of the score) | Answered | Sufficient among answered | Insufficient refused | Sufficient refused |
|---|---|---|---|---|
| -5.3079 (0%) | 100% | 78% | 0/11 | 0/39 |
| -1.0882 (10%) | 90% | 80% | 2/11 | 3/39 |
| -0.4318 (20%) | 80% | 80% | 3/11 | 7/39 |
| 0.5855 (30%) | 70% | 86% | 6/11 | 9/39 |
| 2.0335 (40%) | 60% | 83% | 6/11 | 14/39 |
| 2.9987 (50%) | 50% | 84% | 7/11 | 18/39 |
