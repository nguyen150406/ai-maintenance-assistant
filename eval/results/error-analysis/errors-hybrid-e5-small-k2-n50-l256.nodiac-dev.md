# error-analysis: where the answer is lost, dev/nodiac

Answer = a grade-2 section. Rank of the best one after each stage; the last stage, `hybrid-e5-small-k2-n50-l256`, reads the top 50 of `hybrid-e5-small`. ok: rank ≤ 3. low: rank ≤ 10. ranked low: in reach of the last stage, left below 10. too deep: retrieved below the top 50. not retrieved: outside the top 100 of `hybrid-e5-small`. Ranks count judged sections only (pool depth 10).

| Outcome | vi- | All |
|---|---|---|
| ok | 17 | 17 |
| low | 8 | 8 |
| ranked low | 3 | 3 |
| no answer in the KB | 1 | 1 |

| Query | Language | Type | Answers | In another language | `hybrid-e5-small` | `hybrid-e5-small-k2-n50-l256` | Outcome |
|---|---|---|---|---|---|---|---|
| q-dev-001 | vi- | error_code | 2 | 0 | 2 | 1 | ok |
| q-dev-003 | vi- | error_code | 4 | 0 | 2 | 2 | ok |
| q-dev-006 | vi- | error_code | 1 | 0 | 1 | 1 | ok |
| q-dev-007 | vi- | error_code | 2 | 0 | 1 | 1 | ok |
| q-dev-009 | vi- | how_to | 3 | 1 | 3 | 1 | ok |
| q-dev-014 | vi- | model_specific | 12 | 2 | 3 | 1 | ok |
| q-dev-015 | vi- | model_specific | 2 | 0 | 1 | 1 | ok |
| q-dev-025 | vi- | ambiguous | 4 | 0 | 5 | 1 | ok |
| q-dev-026 | vi- | symptom | 27 | 8 | 5 | 1 | ok |
| q-dev-029 | vi- | symptom | 17 | 0 | 2 | 1 | ok |
| q-dev-035 | vi- | symptom | 19 | 7 | 1 | 1 | ok |
| q-dev-037 | vi- | symptom | 10 | 5 | 2 | 1 | ok |
| q-dev-038 | vi- | symptom | 7 | 0 | 2 | 1 | ok |
| q-dev-039 | vi- | symptom | 7 | 1 | 1 | 1 | ok |
| q-dev-044 | vi- | symptom | 11 | 0 | 1 | 1 | ok |
| q-dev-046 | vi- | symptom | 3 | 0 | 1 | 1 | ok |
| q-dev-050 | vi- | symptom | 6 | 0 | 5 | 1 | ok |
| q-dev-004 | vi- | error_code | 5 | 0 | 14 | 10 | low |
| q-dev-012 | vi- | how_to | 10 | 3 | 6 | 7 | low |
| q-dev-021 | vi- | symptom | 25 | 7 | 3 | 5 | low |
| q-dev-027 | vi- | symptom | 20 | 7 | 2 | 6 | low |
| q-dev-034 | vi- | symptom | 14 | 9 | 10 | 9 | low |
| q-dev-036 | vi- | symptom | 7 | 1 | 3 | 8 | low |
| q-dev-043 | vi- | symptom | 22 | 0 | 1 | 4 | low |
| q-dev-048 | vi- | symptom | 2 | 0 | 3 | 7 | low |
| q-dev-018 | vi- | ambiguous | 3 | 0 | 46 | 13 | ranked low |
| q-dev-020 | vi- | ambiguous | 4 | 1 | 16 | 23 | ranked low |
| q-dev-030 | vi- | symptom | 8 | 0 | 8 | 11 | ranked low |
| q-dev-022 | vi- | symptom | 0 | 0 | – | – | no answer in the KB |
