# k6-llm-rerank: can `k6-haiku-n20` tell when its top 5 holds no answer? (dev, nodiac, signal: g5-score-signal/g5-minilm-stage)

79 instances of 50 queries; sufficient (a grade-2 section in the top 5): 71 (90%); judged@5 1.00. Signal: the top score of g5-score-signal/g5-minilm-stage. AUROC 0.870, 95% CI [0.758, 0.963] (bootstrap over queries).

Answer only when the top score is at least the threshold:

| Threshold (quantile of the score) | Answered | Sufficient among answered | Insufficient refused | Sufficient refused |
|---|---|---|---|---|
| -5.3079 (0%) | 100% | 90% | 0/8 | 0/71 |
| -1.5596 (10%) | 90% | 92% | 2/8 | 6/71 |
| -0.6564 (20%) | 80% | 94% | 4/8 | 12/71 |
| 0.1998 (30%) | 70% | 100% | 8/8 | 16/71 |
| 1.4912 (40%) | 59% | 100% | 8/8 | 24/71 |
| 3.1015 (50%) | 51% | 100% | 8/8 | 31/71 |
