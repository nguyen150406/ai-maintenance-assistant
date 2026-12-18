# error-analysis: where the answer is lost, dev/nodiac

Answer = a grade-2 section. Rank of the best one after each stage; the last stage, `k6-haiku-n20`, reads the top 20 of `g5-minilm-stage`. ok: rank ≤ 3. low: rank ≤ 10. ranked low: in reach of the last stage, left below 10. too deep: retrieved below the top 20. not retrieved: outside the top 100 of `g5-minilm-stage`. Ranks count judged sections only (pool depth 10).

| Outcome | vi- | All |
|---|---|---|
| ok | 26 | 26 |
| low | 2 | 2 |
| no answer in the KB | 1 | 1 |

| Query | Language | Type | Answers | In another language | `g5-minilm-stage` | `k6-haiku-n20` | Outcome |
|---|---|---|---|---|---|---|---|
| q-dev-001 | vi- | error_code | 2 | 0 | 1 | 1 | ok |
| q-dev-003 | vi- | error_code | 4 | 0 | 2 | 1 | ok |
| q-dev-004 | vi- | error_code | 5 | 0 | 3 | 2 | ok |
| q-dev-006 | vi- | error_code | 1 | 0 | 4 | 1 | ok |
| q-dev-007 | vi- | error_code | 2 | 0 | 1 | 1 | ok |
| q-dev-009 | vi- | how_to | 3 | 1 | 1 | 1 | ok |
| q-dev-012 | vi- | how_to | 10 | 3 | 3 | 1 | ok |
| q-dev-014 | vi- | model_specific | 12 | 2 | 1 | 1 | ok |
| q-dev-015 | vi- | model_specific | 2 | 0 | 1 | 1 | ok |
| q-dev-021 | vi- | symptom | 26 | 8 | 4 | 2 | ok |
| q-dev-025 | vi- | ambiguous | 4 | 0 | 1 | 1 | ok |
| q-dev-026 | vi- | symptom | 28 | 9 | 1 | 1 | ok |
| q-dev-027 | vi- | symptom | 24 | 9 | 1 | 1 | ok |
| q-dev-029 | vi- | symptom | 18 | 0 | 1 | 1 | ok |
| q-dev-030 | vi- | symptom | 8 | 0 | 1 | 1 | ok |
| q-dev-034 | vi- | symptom | 15 | 9 | 5 | 1 | ok |
| q-dev-035 | vi- | symptom | 20 | 8 | 1 | 1 | ok |
| q-dev-036 | vi- | symptom | 7 | 1 | 4 | 1 | ok |
| q-dev-037 | vi- | symptom | 10 | 5 | 2 | 1 | ok |
| q-dev-038 | vi- | symptom | 7 | 0 | 1 | 1 | ok |
| q-dev-039 | vi- | symptom | 7 | 1 | 4 | 1 | ok |
| q-dev-043 | vi- | symptom | 23 | 0 | 7 | 2 | ok |
| q-dev-044 | vi- | symptom | 11 | 0 | 2 | 1 | ok |
| q-dev-046 | vi- | symptom | 3 | 0 | 1 | 1 | ok |
| q-dev-048 | vi- | symptom | 2 | 0 | 1 | 1 | ok |
| q-dev-050 | vi- | symptom | 6 | 0 | 1 | 1 | ok |
| q-dev-018 | vi- | ambiguous | 3 | 0 | 5 | 9 | low |
| q-dev-020 | vi- | ambiguous | 5 | 1 | 10 | 10 | low |
| q-dev-022 | vi- | symptom | 0 | 0 | – | – | no answer in the KB |
