# g1-answers: can `k3-minilm-n50-bigram` tell when its top 3 holds no answer? (dev)

50 instances of 50 queries; sufficient (a grade-2 section in the top 3): 38 (76%); judged@3 1.00. Signal: the top score. AUROC 0.660, 95% CI [0.496, 0.815] (bootstrap over queries).

Answer only when the top score is at least the threshold:

| Threshold (quantile of the score) | Answered | Sufficient among answered | Insufficient refused | Sufficient refused |
|---|---|---|---|---|
| -5.3079 (0%) | 100% | 76% | 0/12 | 0/38 |
| -1.0882 (10%) | 90% | 78% | 2/12 | 3/38 |
| -0.4318 (20%) | 80% | 78% | 3/12 | 7/38 |
| 0.5855 (30%) | 70% | 83% | 6/12 | 9/38 |
| 2.0335 (40%) | 60% | 80% | 6/12 | 14/38 |
| 2.9987 (50%) | 50% | 84% | 8/12 | 17/38 |

With the LLM's abstention (`k3-minilm-n50-bigram.claude-haiku-5-5.vi-k3-low.dev.jsonl`, 50 queries): answer only when the LLM answered and the top score is at least the threshold. 0% = the LLM alone.

| Threshold (quantile of the score) | Answered | Sufficient among answered | Insufficient refused | Sufficient refused |
|---|---|---|---|---|
| -5.3079 (0%) | 70% | 94% | 10/12 | 5/38 |
| -1.0882 (10%) | 66% | 94% | 10/12 | 7/38 |
| -0.4318 (20%) | 60% | 93% | 10/12 | 10/38 |
| 0.5855 (30%) | 54% | 96% | 11/12 | 12/38 |
| 2.0335 (40%) | 44% | 95% | 11/12 | 17/38 |
| 2.9987 (50%) | 40% | 95% | 11/12 | 19/38 |
