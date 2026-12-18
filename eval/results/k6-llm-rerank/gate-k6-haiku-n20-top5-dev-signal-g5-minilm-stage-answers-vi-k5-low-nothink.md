# k6-llm-rerank: can `k6-haiku-n20` tell when its top 5 holds no answer? (dev, signal: g5-score-signal/g5-minilm-stage)

50 instances of 50 queries; sufficient (a grade-2 section in the top 5): 45 (90%); judged@5 1.00. Signal: the top score of g5-score-signal/g5-minilm-stage. AUROC 0.889, 95% CI [0.775, 0.977] (bootstrap over queries).

Answer only when the top score is at least the threshold:

| Threshold (quantile of the score) | Answered | Sufficient among answered | Insufficient refused | Sufficient refused |
|---|---|---|---|---|
| -5.3079 (0%) | 100% | 90% | 0/5 | 0/45 |
| -1.0702 (10%) | 90% | 93% | 2/5 | 3/45 |
| -0.4318 (20%) | 80% | 95% | 3/5 | 7/45 |
| 0.8240 (30%) | 70% | 100% | 5/5 | 10/45 |
| 2.0335 (40%) | 60% | 100% | 5/5 | 15/45 |
| 3.2226 (50%) | 50% | 100% | 5/5 | 20/45 |

With the LLM's abstention (`k6-haiku-n20.claude-haiku-5-5.vi-k5-low-nothink.dev.jsonl`, 50 queries): answer only when the LLM answered and the top score is at least the threshold. 0% = the LLM alone.

| Threshold (quantile of the score) | Answered | Sufficient among answered | Insufficient refused | Sufficient refused |
|---|---|---|---|---|
| -5.3079 (0%) | 94% | 96% | 3/5 | 0/45 |
| -1.0702 (10%) | 86% | 98% | 4/5 | 3/45 |
| -0.4318 (20%) | 76% | 100% | 5/5 | 7/45 |
| 0.8240 (30%) | 70% | 100% | 5/5 | 10/45 |
| 2.0335 (40%) | 60% | 100% | 5/5 | 15/45 |
| 3.2226 (50%) | 50% | 100% | 5/5 | 20/45 |
