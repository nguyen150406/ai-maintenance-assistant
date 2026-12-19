# A3 threshold sweep, composed offline from the `never` (g5-minilm-stage) and `always` (a3-crag-always-r1) runs

A query takes the always-run's nDCG@10 when the baseline top score (mMiniLM) is under the threshold, else the baseline's. Thresholds are quantiles of the baseline top score on the same queries: descriptive, not a tuned choice.

## dev (n 50, baseline 0.5991, judged@10 always 0.982, corrected queries 50)

| Trigger under | Threshold | Trigger rate | Δ nDCG@10 | 95% CI | Better / worse |
|---|---|---|---|---|---|
| never | -inf | 0.00 | +0.0000 | [+0.0000, +0.0000] | 0 / 0 |
| q10 | -1.070 | 0.10 | +0.0041 | [-0.0004, +0.0109] | 2 / 1 |
| q25 | 0.257 | 0.26 | +0.0103 | [-0.0027, +0.0266] | 5 / 3 |
| q50 | 3.223 | 0.50 | +0.0152 | [-0.0014, +0.0345] | 9 / 5 |
| q75 | 5.524 | 0.74 | +0.0168 | [-0.0026, +0.0384] | 14 / 8 |
| always | inf | 1.00 | +0.0111 | [-0.0098, +0.0339] | 14 / 12 |

## dev.xl (n 50, baseline 0.5503, judged@10 always 0.966, corrected queries 50)

| Trigger under | Threshold | Trigger rate | Δ nDCG@10 | 95% CI | Better / worse |
|---|---|---|---|---|---|
| never | -inf | 0.00 | +0.0000 | [+0.0000, +0.0000] | 0 / 0 |
| q10 | -2.152 | 0.10 | +0.0126 | [-0.0058, +0.0367] | 3 / 2 |
| q25 | -0.732 | 0.26 | +0.0346 | [+0.0050, +0.0719] | 7 / 4 |
| q50 | 1.536 | 0.50 | +0.0319 | [-0.0006, +0.0715] | 10 / 12 |
| q75 | 4.145 | 0.74 | +0.0496 | [+0.0128, +0.0925] | 15 / 13 |
| always | inf | 1.00 | +0.0472 | [+0.0079, +0.0908] | 19 / 17 |

