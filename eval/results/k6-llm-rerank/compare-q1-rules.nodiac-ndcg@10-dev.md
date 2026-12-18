# k6-llm-rerank: ndcg@10 on dev/nodiac, baseline q1-rules.nodiac

Baseline mean 0.6624. Paired randomization test (10000 sign flips, seed 0); Holm across the 4 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| k6-bge-haiku-n10-nothink.nodiac | 0.6956 | +0.0333 | [+0.0129, +0.0551] | 0.0040 | 0.0080 | 20/5/4 | 29 | 0.0590 | 0.0307 |
| k6-bge-haiku-n10.nodiac | 0.7104 | +0.0480 | [+0.0304, +0.0680] | 0.0001 | 0.0004 | 22/6/1 | 29 | 0.0526 | 0.0273 |
| k6-haiku-n20-nothink.nodiac | 0.6900 | +0.0277 | [-0.0119, +0.0655] | 0.1806 | 0.1806 | 16/3/10 | 29 | 0.1082 | 0.0562 |
| k6-haiku-n20.nodiac | 0.7401 | +0.0778 | [+0.0406, +0.1117] | 0.0004 | 0.0012 | 23/3/3 | 29 | 0.0977 | 0.0508 |
