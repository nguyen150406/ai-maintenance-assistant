# q1-llm-slots: ndcg@10 on dev/xl, baseline g5-minilm-stage.xl

Baseline mean 0.5503. Paired randomization test (10000 sign flips, seed 0); Holm across the 2 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| q1-llm-fallback.xl | 0.5503 | +0.0000 | [+0.0000, +0.0000] | 1.0000 | 1.0000 | 0/50/0 | 50 | 0.0000 | 0.0000 |
| q1-llm.xl | 0.5557 | +0.0054 | [+0.0000, +0.0163] | 1.0000 | 1.0000 | 1/49/0 | 50 | 0.0384 | 0.0152 |
