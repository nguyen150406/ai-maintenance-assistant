# error-analysis: where the answer is lost, dev

Answer = a grade-2 section. Rank of the best one after each stage; the last stage, `k6-haiku-n20`, reads the top 20 of `g5-minilm-stage`. ok: rank ≤ 3. low: rank ≤ 10. ranked low: in reach of the last stage, left below 10. too deep: retrieved below the top 20. not retrieved: outside the top 100 of `g5-minilm-stage`. Ranks count judged sections only (pool depth 10).

| Outcome | en | vi+ | vi- | All |
|---|---|---|---|---|
| ok | 6 | 26 | 13 | 45 |
| low | 0 | 2 | 0 | 2 |
| not retrieved | 1 | 0 | 0 | 1 |
| no answer in the KB | 1 | 1 | 0 | 2 |

| Query | Language | Type | Answers | In another language | `g5-minilm-stage` | `k6-haiku-n20` | Outcome |
|---|---|---|---|---|---|---|---|
| q-dev-001 | vi+ | error_code | 2 | 0 | 2 | 1 | ok |
| q-dev-002 | vi- | error_code | 4 | 0 | 1 | 1 | ok |
| q-dev-003 | vi+ | error_code | 4 | 0 | 2 | 2 | ok |
| q-dev-004 | vi+ | error_code | 5 | 0 | 2 | 1 | ok |
| q-dev-005 | vi- | error_code | 2 | 0 | 2 | 1 | ok |
| q-dev-006 | vi+ | error_code | 1 | 0 | 3 | 1 | ok |
| q-dev-007 | vi+ | error_code | 2 | 0 | 1 | 1 | ok |
| q-dev-008 | en | error_code | 2 | 2 | 1 | 1 | ok |
| q-dev-009 | vi+ | how_to | 3 | 1 | 1 | 1 | ok |
| q-dev-010 | vi- | how_to | 7 | 0 | 1 | 1 | ok |
| q-dev-011 | vi- | how_to | 3 | 0 | 1 | 1 | ok |
| q-dev-012 | vi+ | how_to | 10 | 3 | 1 | 1 | ok |
| q-dev-013 | en | how_to | 7 | 7 | 2 | 1 | ok |
| q-dev-014 | vi+ | model_specific | 12 | 2 | 1 | 1 | ok |
| q-dev-015 | vi+ | model_specific | 2 | 0 | 1 | 1 | ok |
| q-dev-016 | vi- | model_specific | 7 | 0 | 2 | 1 | ok |
| q-dev-017 | en | symptom | 12 | 7 | 1 | 1 | ok |
| q-dev-019 | vi- | ambiguous | 19 | 0 | 4 | 1 | ok |
| q-dev-021 | vi+ | symptom | 26 | 8 | 2 | 1 | ok |
| q-dev-023 | vi- | symptom | 13 | 6 | 1 | 1 | ok |
| q-dev-024 | en | symptom | 11 | 6 | 1 | 1 | ok |
| q-dev-025 | vi+ | ambiguous | 4 | 0 | 1 | 1 | ok |
| q-dev-026 | vi+ | symptom | 28 | 9 | 1 | 1 | ok |
| q-dev-027 | vi+ | symptom | 24 | 9 | 1 | 1 | ok |
| q-dev-028 | vi- | symptom | 5 | 0 | 1 | 1 | ok |
| q-dev-029 | vi+ | symptom | 18 | 0 | 1 | 1 | ok |
| q-dev-030 | vi+ | symptom | 8 | 0 | 1 | 1 | ok |
| q-dev-032 | en | symptom | 12 | 5 | 2 | 1 | ok |
| q-dev-033 | vi- | symptom | 20 | 12 | 2 | 1 | ok |
| q-dev-034 | vi+ | symptom | 15 | 9 | 1 | 1 | ok |
| q-dev-035 | vi+ | symptom | 20 | 8 | 1 | 1 | ok |
| q-dev-036 | vi+ | symptom | 7 | 1 | 4 | 1 | ok |
| q-dev-037 | vi+ | symptom | 10 | 5 | 1 | 1 | ok |
| q-dev-038 | vi+ | symptom | 7 | 0 | 1 | 1 | ok |
| q-dev-039 | vi+ | symptom | 7 | 1 | 3 | 1 | ok |
| q-dev-040 | vi- | symptom | 1 | 0 | 14 | 1 | ok |
| q-dev-041 | en | symptom | 4 | 4 | 1 | 1 | ok |
| q-dev-042 | vi- | symptom | 5 | 0 | 1 | 1 | ok |
| q-dev-043 | vi+ | symptom | 23 | 0 | 7 | 1 | ok |
| q-dev-044 | vi+ | symptom | 11 | 0 | 1 | 1 | ok |
| q-dev-045 | vi- | symptom | 17 | 0 | 6 | 1 | ok |
| q-dev-046 | vi+ | symptom | 3 | 0 | 1 | 1 | ok |
| q-dev-048 | vi+ | symptom | 2 | 0 | 1 | 1 | ok |
| q-dev-049 | vi- | symptom | 1 | 0 | 2 | 1 | ok |
| q-dev-050 | vi+ | symptom | 6 | 0 | 1 | 1 | ok |
| q-dev-018 | vi+ | ambiguous | 3 | 0 | 10 | 7 | low |
| q-dev-020 | vi+ | ambiguous | 5 | 1 | 10 | 10 | low |
| q-dev-031 | en | symptom | 1 | 1 | – | – | not retrieved |
| q-dev-022 | vi+ | symptom | 0 | 0 | – | – | no answer in the KB |
| q-dev-047 | en | symptom | 0 | 0 | – | – | no answer in the KB |
