# k6-llm-rerank: ndcg@10 on dev/xl, baseline q1-rules.xl

Baseline mean 0.6080. Paired randomization test (10000 sign flips, seed 0); Holm across the 4 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| k6-bge-haiku-n10-nothink.xl | 0.6258 | +0.0179 | [+0.0007, +0.0354] | 0.0477 | 0.0954 | 24/14/12 | 50 | 0.0631 | 0.0250 |
| k6-bge-haiku-n10.xl | 0.6357 | +0.0277 | [+0.0147, +0.0415] | 0.0001 | 0.0004 | 30/12/8 | 50 | 0.0493 | 0.0195 |
| k6-haiku-n20-nothink.xl | 0.6345 | +0.0266 | [-0.0029, +0.0569] | 0.0881 | 0.0954 | 23/8/19 | 50 | 0.1077 | 0.0426 |
| k6-haiku-n20.xl | 0.6624 | +0.0544 | [+0.0285, +0.0809] | 0.0002 | 0.0006 | 31/11/8 | 50 | 0.0954 | 0.0378 |
