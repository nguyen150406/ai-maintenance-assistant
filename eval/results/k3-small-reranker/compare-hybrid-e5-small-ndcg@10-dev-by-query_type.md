# k3-small-reranker: ndcg@10 on dev, baseline hybrid-e5-small

Baseline mean 0.4379. Paired randomization test (10000 sign flips, seed 0); Holm across the 5 systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference found 80% of the time at alpha 0.05, from the spread of the differences.

| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |
|---|---|---|---|---|---|---|---|---|---|
| hybrid-e5-small-k2-n50-l256 | 0.5896 | +0.1517 | [+0.0743, +0.2239] | 0.0002 | 0.0008 | 37/5/8 | 50 | 0.2720 | 0.1077 |
| k3-minilm-int8-n50 | 0.4887 | +0.0508 | [-0.0022, +0.1030] | 0.0623 | 0.1869 | 28/4/18 | 50 | 0.1909 | 0.0756 |
| k3-minilm-n20 | 0.4659 | +0.0280 | [-0.0140, +0.0701] | 0.1969 | 0.1969 | 25/6/19 | 50 | 0.1526 | 0.0604 |
| k3-minilm-n50 | 0.4897 | +0.0518 | [-0.0039, +0.1065] | 0.0714 | 0.1869 | 30/4/16 | 50 | 0.2005 | 0.0794 |
| k3-minilm-n50-bigram | 0.5513 | +0.1134 | [+0.0671, +0.1624] | 0.0001 | 0.0005 | 34/5/11 | 50 | 0.1769 | 0.0701 |

## Δ by query_type (descriptive, no test)

| query_type | n | hybrid-e5-small-k2-n50-l256 | k3-minilm-int8-n50 | k3-minilm-n20 | k3-minilm-n50 | k3-minilm-n50-bigram |
|---|---|---|---|---|---|---|
| ambiguous | 4 | +0.3267 (4) | +0.0623 (4) | +0.1267 (4) | +0.0979 (4) | +0.2707 (4) |
| error_code | 8 | +0.2614 (8) | +0.1815 (8) | +0.0891 (8) | +0.1646 (8) | +0.1376 (8) |
| how_to | 5 | -0.0434 (5) | -0.0325 (5) | +0.0041 (5) | -0.0284 (5) | +0.0578 (5) |
| model_specific | 3 | +0.0172 (3) | +0.0622 (3) | +0.0355 (3) | +0.0557 (3) | +0.2539 (3) |
| symptom | 30 | +0.1451 (30) | +0.0271 (30) | +0.0018 (30) | +0.0286 (30) | +0.0812 (30) |
