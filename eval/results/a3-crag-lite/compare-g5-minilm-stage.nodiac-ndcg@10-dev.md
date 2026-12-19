# a3-crag-lite: ndcg@10 on dev/nodiac, baseline g5-minilm-stage.nodiac

Baseline mean 0.5774. Paired randomization test (10000 sign flips, seed 0); Holm across the 2 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-always-r1.nodiac | 0.6052 | +0.0278 | [-0.0101, +0.0698] | 0.2038 | 0.4076 | 8/15/6 | 29 | 0.1133 | 0.0589 |
| a3-crag-always-r2.nodiac | 0.5567 | -0.0207 | [-0.0925, +0.0382] | 0.6054 | 0.6054 | 5/15/9 | 29 | 0.1835 | 0.0954 |
