# q1-llm-slots: ndcg@10 on dev/nodiac, baseline g5-minilm-stage.nodiac

Baseline mean 0.5774. Paired randomization test (10000 sign flips, seed 0); Holm across the 2 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| q1-llm-fallback.nodiac | 0.5774 | +0.0000 | [+0.0000, +0.0000] | 1.0000 | 1.0000 | 0/29/0 | 29 | 0.0000 | 0.0000 |
| q1-llm.nodiac | 0.5774 | +0.0000 | [+0.0000, +0.0000] | 1.0000 | 1.0000 | 0/29/0 | 29 | 0.0000 | 0.0000 |
