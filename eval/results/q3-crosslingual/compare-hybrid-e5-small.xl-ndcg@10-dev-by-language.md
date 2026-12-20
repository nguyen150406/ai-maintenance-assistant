# q3-crosslingual: ndcg@10 on dev/xl, baseline hybrid-e5-small.xl

Baseline mean 0.3155. Paired randomization test (10000 sign flips, seed 0); Holm across the 2 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| q3-langfusion-drop.xl | 0.2162 | -0.0993 | [-0.1630, -0.0478] | 0.0002 | 0.0004 | 0/35/15 | 50 | 0.2068 | 0.0819 |
| q3-langfusion-tokens.xl | 0.2471 | -0.0684 | [-0.1257, -0.0230] | 0.0065 | 0.0065 | 1/37/12 | 50 | 0.1868 | 0.0740 |

## Δ by language (descriptive, no test)

| language | n | q3-langfusion-drop.xl | q3-langfusion-tokens.xl |
|---|---|---|---|
| en | 42 | -0.1182 (42) | -0.0814 (42) |
| vi+ | 8 | +0.0000 (8) | +0.0000 (8) |
