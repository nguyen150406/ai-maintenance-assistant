# k6-llm-rerank: can `k6-haiku-n20` tell when its top 5 holds no answer? (dev, signal: k6-llm-rerank/q1-rules)

50 instances of 50 queries; sufficient (a grade-2 section in the top 5): 45 (90%); judged@5 1.00. Signal: the top score of k6-llm-rerank/q1-rules. AUROC 0.818, 95% CI [0.651, 0.955] (bootstrap over queries).

Answer only when the top score is at least the threshold:

| Threshold (quantile of the score) | Answered | Sufficient among answered | Insufficient refused | Sufficient refused |
|---|---|---|---|---|
| 0.0361 (0%) | 100% | 90% | 0/5 | 0/45 |
| 0.2391 (10%) | 90% | 91% | 1/5 | 4/45 |
| 0.3808 (20%) | 80% | 92% | 2/5 | 8/45 |
| 0.6354 (30%) | 70% | 94% | 3/5 | 12/45 |
| 0.7546 (40%) | 60% | 100% | 5/5 | 15/45 |
| 0.8199 (50%) | 50% | 100% | 5/5 | 20/45 |
