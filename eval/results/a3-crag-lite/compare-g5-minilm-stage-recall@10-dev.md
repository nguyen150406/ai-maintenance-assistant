# a3-crag-lite: recall@10 on dev, baseline g5-minilm-stage

Baseline mean 0.3677. Paired randomization test (10000 sign flips, seed 0); Holm across the 7 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| a3-crag-q10-r1 | 0.3730 | +0.0053 | [+0.0000, +0.0151] | 0.5077 | 1.0000 | 2/48/0 | 50 | 0.0319 | 0.0126 |
| a3-crag-q30-r1 | 0.3784 | +0.0107 | [-0.0005, +0.0250] | 0.1397 | 0.8381 | 6/43/1 | 50 | 0.0473 | 0.0187 |
| a3-crag-q50-r1 | 0.3789 | +0.0112 | [-0.0004, +0.0258] | 0.1123 | 0.7860 | 7/41/2 | 50 | 0.0480 | 0.0190 |
| a3-crag-q70-r1 | 0.3761 | +0.0083 | [-0.0056, +0.0241] | 0.2947 | 1.0000 | 8/37/5 | 50 | 0.0539 | 0.0214 |
| a3-crag-q90-r1 | 0.3732 | +0.0055 | [-0.0171, +0.0275] | 0.6545 | 1.0000 | 9/34/7 | 50 | 0.0810 | 0.0321 |
| a3-crag-always-r1 | 0.3716 | +0.0039 | [-0.0188, +0.0261] | 0.7525 | 1.0000 | 9/33/8 | 50 | 0.0819 | 0.0324 |
| a3-crag-always-r2 | 0.3693 | +0.0016 | [-0.0203, +0.0225] | 0.8937 | 1.0000 | 9/34/7 | 50 | 0.0775 | 0.0307 |
