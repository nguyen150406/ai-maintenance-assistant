# g5-combined-gate: can `k6-haiku-n20-lro` tell when its top 5 holds no answer? (dev, signal: g5-combined-gate/g5-minilm-stage-lro)

50 instances of 50 queries; sufficient (a grade-2 section in the top 5): 0 (0%); judged@5 1.00. Signal: the top score of g5-combined-gate/g5-minilm-stage-lro. AUROC nan, 95% CI [nan, nan] (bootstrap over queries).

Answer only when the top score is at least the threshold:

| Threshold (quantile of the score) | Answered | Sufficient among answered | Insufficient refused | Sufficient refused |
|---|---|---|---|---|
| -5.3898 (0%) | 100% | 0% | 0/50 | 0/0 |
| -2.8887 (10%) | 90% | 0% | 5/50 | 0/0 |
| -1.7842 (20%) | 80% | 0% | 10/50 | 0/0 |
| -1.5237 (30%) | 70% | 0% | 15/50 | 0/0 |
| -0.6305 (40%) | 60% | 0% | 20/50 | 0/0 |
| 0.4980 (50%) | 50% | 0% | 25/50 | 0/0 |
