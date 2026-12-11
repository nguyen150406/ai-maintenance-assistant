# k1-rerankers: mrr@10 on dev, baseline hybrid-e5-small

Baseline mean 0.7226. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| hybrid-e5-small-rerank20 | 0.7686 | +0.0460 | [-0.0483, +0.1404] | 0.3513 | 1.0000 | 11/33/6 | 50 | 0.3444 | 0.1364 |
| hybrid-e5-small-rerank20-qwen3 | 0.7595 | +0.0369 | [-0.0508, +0.1238] | 0.4224 | 1.0000 | 11/34/5 | 50 | 0.3152 | 0.1248 |
| hybrid-e5-small-rerank20-vi | 0.7475 | +0.0249 | [-0.0909, +0.1410] | 0.6800 | 1.0000 | 10/32/8 | 50 | 0.4158 | 0.1647 |
