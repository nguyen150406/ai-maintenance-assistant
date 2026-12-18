# k6-llm-rerank: can `k6-haiku-n20` tell when its top 5 holds no answer? (dev, nodiac, signal: k6-llm-rerank/q1-rules)

79 instances of 50 queries; sufficient (a grade-2 section in the top 5): 71 (90%); judged@5 1.00. Signal: the top score of k6-llm-rerank/q1-rules. AUROC 0.836, 95% CI [0.701, 0.942] (bootstrap over queries).

Answer only when the top score is at least the threshold:

| Threshold (quantile of the score) | Answered | Sufficient among answered | Insufficient refused | Sufficient refused |
|---|---|---|---|---|
| 0.0181 (0%) | 100% | 90% | 0/8 | 0/71 |
| 0.1848 (10%) | 90% | 92% | 2/8 | 6/71 |
| 0.3352 (20%) | 80% | 94% | 4/8 | 12/71 |
| 0.4711 (30%) | 70% | 96% | 6/8 | 18/71 |
| 0.6737 (40%) | 59% | 98% | 7/8 | 25/71 |
| 0.7789 (50%) | 51% | 100% | 8/8 | 31/71 |
