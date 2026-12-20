# g1-noise: 4 runs of one setting on the same contexts (dev)

50 queries, 45 of them with a grade-2 section in the context. Setting: `k6-haiku-n20`, claude-haiku-5-5, prompt `vi`, k 5, effort low, thinking disabled.

| Run | Source | Calls | Abstained | On | Of them with a grade-2 section | In this run only |
|---|---|---|---|---|---|---|
| 1 | `k6-llm-rerank/k6-haiku-n20.claude-haiku-5-5.vi-k5-low-nothink` | cache | 3 | 018, 020, 031 | none | none |
| 2 | `g1-noise/live-1/k6-haiku-n20.claude-haiku-5-5.vi-k5-low-nothink` | live | 5 | 017, 018, 031, 045, 047 | 017, 045 | 017, 045 |
| 3 | `g1-noise/live-2/k6-haiku-n20.claude-haiku-5-5.vi-k5-low-nothink` | live | 3 | 020, 031, 047 | none | none |
| 4 | `g1-noise/live-3/k6-haiku-n20.claude-haiku-5-5.vi-k5-low-nothink` | live | 5 | 018, 020, 031, 032, 047 | 032 | 032 |

Abstained in all 4 runs: 031. In none: 43 queries. In some: 6 queries (017, 018, 020, 032, 045, 047), 3 of them with a grade-2 section in the context (017, 032, 045).

| Query | Abstained in | Runs | Grades of the context |
|---|---|---|---|
| q-dev-017 | 1 of 4 | 2 | 2 2 2 2 1 |
| q-dev-018 | 3 of 4 | 1 2 4 | 0 0 0 0 0 |
| q-dev-020 | 3 of 4 | 1 3 4 | 0 0 0 0 0 |
| q-dev-031 | 4 of 4 | 1 2 3 4 | 0 0 0 0 0 |
| q-dev-032 | 1 of 4 | 4 | 2 1 2 2 2 |
| q-dev-045 | 1 of 4 | 2 | 2 2 2 2 1 |
| q-dev-047 | 3 of 4 | 2 3 4 | 1 1 1 0 0 |

Answers of two runs: word-set Jaccard over all queries (`answerdiff.jaccard`).

| Runs | Identical answers | Jaccard mean | Jaccard min | Abstention decisions that differ |
|---|---|---|---|---|
| 1 and 2 | 0 | 0.50 | 0.04 | 4 |
| 1 and 3 | 0 | 0.47 | 0.03 | 2 |
| 1 and 4 | 0 | 0.49 | 0.03 | 2 |
| 2 and 3 | 0 | 0.50 | 0.02 | 4 |
| 2 and 4 | 0 | 0.50 | 0.04 | 4 |
| 3 and 4 | 0 | 0.49 | 0.02 | 2 |

Live runs: 150 calls, 379,056 tokens in, 104,246 out, 0.090 USD (from the records; a live call is not in `usage.jsonl`).
