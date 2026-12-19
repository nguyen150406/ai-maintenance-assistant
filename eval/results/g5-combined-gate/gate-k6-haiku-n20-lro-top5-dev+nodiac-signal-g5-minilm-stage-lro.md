# g5-combined-gate: can `k6-haiku-n20-lro` tell when its top 5 holds no answer? (dev, nodiac, signal: g5-combined-gate/g5-minilm-stage-lro)

79 instances of 50 queries; sufficient (a grade-2 section in the top 5): 0 (0%); judged@5 1.00. Signal: the top score of g5-combined-gate/g5-minilm-stage-lro. AUROC nan, 95% CI [nan, nan] (bootstrap over queries).

Answer only when the top score is at least the threshold:

| Threshold (quantile of the score) | Answered | Sufficient among answered | Insufficient refused | Sufficient refused |
|---|---|---|---|---|
| -5.7015 (0%) | 100% | 0% | 0/79 | 0/0 |
| -2.8700 (10%) | 90% | 0% | 8/79 | 0/0 |
| -1.8190 (20%) | 80% | 0% | 16/79 | 0/0 |
| -1.3756 (30%) | 70% | 0% | 24/79 | 0/0 |
| -0.6463 (40%) | 59% | 0% | 32/79 | 0/0 |
| 0.1680 (50%) | 51% | 0% | 39/79 | 0/0 |
