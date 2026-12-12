# k4-combined: where the answer is lost, dev

Answer = a grade-2 section. Rank of the best one after each stage; the last stage, `k3-minilm-n50-bigram`, reads the top 50 of `q2-bigram-fuse`. ok: rank ≤ 3. low: rank ≤ 10. ranked low: in reach of the last stage, left below 10. too deep: retrieved below the top 50. not retrieved: outside the top 100 of `q2-bigram-fuse`. Ranks count judged sections only (pool depth 10).

| Outcome | en | vi+ | vi- | All |
|---|---|---|---|---|
| ok | 4 | 24 | 10 | 38 |
| low | 0 | 3 | 2 | 5 |
| ranked low | 0 | 1 | 1 | 2 |
| too deep | 2 | 0 | 0 | 2 |
| not retrieved | 1 | 0 | 0 | 1 |
| no answer in the KB | 1 | 1 | 0 | 2 |

| Query | Language | Type | Answers | In another language | `hybrid-e5-small` | `q2-bigram-fuse` | `k3-minilm-n50-bigram` | Outcome |
|---|---|---|---|---|---|---|---|---|
| q-dev-001 | vi+ | error_code | 2 | 0 | 3 | 3 | 3 | ok |
| q-dev-002 | vi- | error_code | 4 | 0 | 6 | 6 | 1 | ok |
| q-dev-003 | vi+ | error_code | 4 | 0 | 2 | 2 | 2 | ok |
| q-dev-004 | vi+ | error_code | 5 | 0 | 20 | 20 | 2 | ok |
| q-dev-005 | vi- | error_code | 2 | 0 | 2 | 2 | 2 | ok |
| q-dev-006 | vi+ | error_code | 1 | 0 | 5 | 5 | 3 | ok |
| q-dev-007 | vi+ | error_code | 2 | 0 | 1 | 1 | 1 | ok |
| q-dev-009 | vi+ | how_to | 3 | 1 | 1 | 1 | 1 | ok |
| q-dev-010 | vi- | how_to | 6 | 0 | 1 | 1 | 1 | ok |
| q-dev-011 | vi- | how_to | 3 | 0 | 1 | 1 | 1 | ok |
| q-dev-012 | vi+ | how_to | 10 | 3 | 1 | 1 | 1 | ok |
| q-dev-014 | vi+ | model_specific | 12 | 2 | 1 | 1 | 1 | ok |
| q-dev-015 | vi+ | model_specific | 2 | 0 | 1 | 1 | 1 | ok |
| q-dev-016 | vi- | model_specific | 7 | 0 | 1 | 1 | 2 | ok |
| q-dev-017 | en | symptom | 12 | 7 | 1 | 1 | 1 | ok |
| q-dev-021 | vi+ | symptom | 25 | 7 | 1 | 1 | 2 | ok |
| q-dev-023 | vi- | symptom | 11 | 4 | 1 | 1 | 1 | ok |
| q-dev-024 | en | symptom | 11 | 6 | 1 | 1 | 1 | ok |
| q-dev-025 | vi+ | ambiguous | 4 | 0 | 5 | 5 | 1 | ok |
| q-dev-026 | vi+ | symptom | 27 | 8 | 1 | 1 | 1 | ok |
| q-dev-027 | vi+ | symptom | 20 | 7 | 2 | 2 | 1 | ok |
| q-dev-028 | vi- | symptom | 4 | 0 | 10 | 1 | 1 | ok |
| q-dev-029 | vi+ | symptom | 17 | 0 | 1 | 1 | 1 | ok |
| q-dev-030 | vi+ | symptom | 8 | 0 | 1 | 1 | 1 | ok |
| q-dev-032 | en | symptom | 11 | 4 | 3 | 3 | 2 | ok |
| q-dev-033 | vi- | symptom | 19 | 11 | 2 | 1 | 3 | ok |
| q-dev-034 | vi+ | symptom | 14 | 9 | 1 | 1 | 1 | ok |
| q-dev-035 | vi+ | symptom | 19 | 7 | 1 | 1 | 1 | ok |
| q-dev-037 | vi+ | symptom | 10 | 5 | 7 | 7 | 1 | ok |
| q-dev-038 | vi+ | symptom | 7 | 0 | 1 | 1 | 1 | ok |
| q-dev-039 | vi+ | symptom | 7 | 1 | 1 | 1 | 3 | ok |
| q-dev-041 | en | symptom | 4 | 4 | 8 | 8 | 1 | ok |
| q-dev-042 | vi- | symptom | 5 | 0 | 1 | 1 | 1 | ok |
| q-dev-044 | vi+ | symptom | 11 | 0 | 2 | 2 | 1 | ok |
| q-dev-046 | vi+ | symptom | 3 | 0 | 1 | 1 | 1 | ok |
| q-dev-048 | vi+ | symptom | 2 | 0 | 1 | 1 | 1 | ok |
| q-dev-049 | vi- | symptom | 1 | 0 | 1 | 2 | 2 | ok |
| q-dev-050 | vi+ | symptom | 6 | 0 | 1 | 1 | 1 | ok |
| q-dev-018 | vi+ | ambiguous | 3 | 0 | 14 | 14 | 10 | low |
| q-dev-019 | vi- | ambiguous | 18 | 0 | 2 | 2 | 4 | low |
| q-dev-020 | vi+ | ambiguous | 4 | 1 | 16 | 16 | 10 | low |
| q-dev-043 | vi+ | symptom | 22 | 0 | 5 | 5 | 7 | low |
| q-dev-045 | vi- | symptom | 14 | 0 | 4 | 3 | 10 | low |
| q-dev-036 | vi+ | symptom | 7 | 1 | 9 | 9 | 13 | ranked low |
| q-dev-040 | vi- | symptom | 1 | 0 | 19 | 1 | 18 | ranked low |
| q-dev-008 | en | error_code | 2 | 2 | 68 | 68 | 68 | too deep |
| q-dev-013 | en | how_to | 6 | 6 | 58 | 58 | 58 | too deep |
| q-dev-031 | en | symptom | 1 | 1 | – | – | – | not retrieved |
| q-dev-022 | vi+ | symptom | 0 | 0 | – | – | – | no answer in the KB |
| q-dev-047 | en | symptom | 0 | 0 | – | – | – | no answer in the KB |
