# k4-combined: ndcg@10 on dev/nodiac, baseline k3-minilm-n50-bigram.nodiac

Baseline mean 0.5280. Paired randomization test (10000 sign flips, seed 0); Holm across the 3 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| k4-minilm-n20-bigram.nodiac | 0.5226 | -0.0054 | [-0.0262, +0.0162] | 0.6239 | 0.9873 | 9/10/10 | 29 | 0.0584 | 0.0304 |
| k4-m3-minilm-n50-bigram.nodiac | 0.5390 | +0.0110 | [-0.0095, +0.0383] | 0.4937 | 0.9873 | 7/18/4 | 29 | 0.0686 | 0.0357 |
| k4-tr-minilm-n50-bigram.nodiac | 0.5053 | -0.0226 | [-0.0631, +0.0133] | 0.3053 | 0.9158 | 5/16/8 | 29 | 0.1098 | 0.0571 |
