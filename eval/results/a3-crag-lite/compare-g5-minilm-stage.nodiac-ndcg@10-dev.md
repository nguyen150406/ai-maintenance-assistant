# a3-crag-lite: ndcg@10 on dev/nodiac, baseline g5-minilm-stage.nodiac

Baseline mean 0.5774. Paired randomization test (10000 sign flips, seed 0); Holm across the 7 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-q10-r1.nodiac | 0.6011 | +0.0237 | [-0.0090, +0.0614] | 0.1524 | 1.0000 | 5/23/1 | 29 | 0.0988 | 0.0514 |
| a3-crag-q30-r1.nodiac | 0.6014 | +0.0240 | [-0.0130, +0.0656] | 0.2692 | 1.0000 | 6/19/4 | 29 | 0.1111 | 0.0578 |
| a3-crag-q50-r1.nodiac | 0.6072 | +0.0299 | [-0.0080, +0.0714] | 0.1725 | 1.0000 | 8/17/4 | 29 | 0.1125 | 0.0585 |
| a3-crag-q70-r1.nodiac | 0.6059 | +0.0286 | [-0.0094, +0.0704] | 0.1909 | 1.0000 | 8/16/5 | 29 | 0.1130 | 0.0588 |
| a3-crag-q90-r1.nodiac | 0.6052 | +0.0278 | [-0.0101, +0.0698] | 0.2038 | 1.0000 | 8/15/6 | 29 | 0.1133 | 0.0589 |
| a3-crag-always-r1.nodiac | 0.6052 | +0.0278 | [-0.0101, +0.0698] | 0.2038 | 1.0000 | 8/15/6 | 29 | 0.1133 | 0.0589 |
| a3-crag-always-r2.nodiac | 0.5567 | -0.0207 | [-0.0925, +0.0382] | 0.6054 | 1.0000 | 5/15/9 | 29 | 0.1835 | 0.0954 |
