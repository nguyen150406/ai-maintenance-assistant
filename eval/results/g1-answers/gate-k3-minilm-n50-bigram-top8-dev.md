# g1-answers: can `k3-minilm-n50-bigram` tell when its top 8 holds no answer? (dev)

50 instances of 50 queries; sufficient (a grade-2 section in the top 8): 40 (80%); judged@8 1.00. Signal: the top score. AUROC 0.700, 95% CI [0.527, 0.867] (bootstrap over queries).

Answer only when the top score is at least the threshold:

| Threshold (quantile of the score) | Answered | Sufficient among answered | Insufficient refused | Sufficient refused |
|---|---|---|---|---|
| -5.3079 (0%) | 100% | 80% | 0/10 | 0/40 |
| -1.0882 (10%) | 90% | 82% | 2/10 | 3/40 |
| -0.4318 (20%) | 80% | 82% | 3/10 | 7/40 |
| 0.5855 (30%) | 70% | 89% | 6/10 | 9/40 |
| 2.0335 (40%) | 60% | 87% | 6/10 | 14/40 |
| 2.9987 (50%) | 50% | 88% | 7/10 | 18/40 |

With the LLM's abstention (`k3-minilm-n50-bigram.claude-haiku-5-5.vi-k8-low.dev.jsonl`, 50 queries): answer only when the LLM answered and the top score is at least the threshold. 0% = the LLM alone.

| Threshold (quantile of the score) | Answered | Sufficient among answered | Insufficient refused | Sufficient refused |
|---|---|---|---|---|
| -5.3079 (0%) | 78% | 92% | 7/10 | 4/40 |
| -1.0882 (10%) | 72% | 92% | 7/10 | 7/40 |
| -0.4318 (20%) | 66% | 91% | 7/10 | 10/40 |
| 0.5855 (30%) | 62% | 90% | 7/10 | 12/40 |
| 2.0335 (40%) | 52% | 88% | 7/10 | 17/40 |
| 2.9987 (50%) | 46% | 91% | 8/10 | 19/40 |
