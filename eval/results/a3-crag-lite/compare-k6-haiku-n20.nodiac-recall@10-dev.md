# a3-crag-lite: recall@10 on dev/nodiac, baseline k6-haiku-n20.nodiac

Baseline mean 0.4127. Paired randomization test (10000 sign flips, seed 0); Holm across the 1 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-q30-haiku.nodiac | 0.4174 | +0.0047 | [-0.0438, +0.0438] | 0.8798 | 0.8798 | 5/21/3 | 29 | 0.1203 | 0.0626 |
