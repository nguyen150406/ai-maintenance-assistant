# k4-combined: where the answer is lost, dev/nodiac

Answer = a grade-2 section. Rank of the best one after each stage; the last stage, `k3-minilm-n50-bigram`, reads the top 50 of `q2-bigram-fuse`. ok: rank ≤ 3. low: rank ≤ 10. ranked low: in reach of the last stage, left below 10. too deep: retrieved below the top 50. not retrieved: outside the top 100 of `q2-bigram-fuse`. Ranks count judged sections only (pool depth 10).

| Outcome | vi- | All |
|---|---|---|
| ok | 18 | 18 |
| low | 8 | 8 |
| ranked low | 2 | 2 |
| no answer in the KB | 1 | 1 |

| Query | Language | Type | Answers | In another language | `hybrid-e5-small` | `q2-bigram-fuse` | `k3-minilm-n50-bigram` | Outcome |
|---|---|---|---|---|---|---|---|---|
| q-dev-001 | vi- | error_code | 2 | 0 | 2 | 2 | 1 | ok |
| q-dev-003 | vi- | error_code | 4 | 0 | 2 | 2 | 2 | ok |
| q-dev-004 | vi- | error_code | 5 | 0 | 14 | 18 | 3 | ok |
| q-dev-007 | vi- | error_code | 2 | 0 | 1 | 1 | 1 | ok |
| q-dev-009 | vi- | how_to | 3 | 1 | 3 | 2 | 1 | ok |
| q-dev-012 | vi- | how_to | 10 | 3 | 6 | 1 | 3 | ok |
| q-dev-014 | vi- | model_specific | 12 | 2 | 3 | 1 | 1 | ok |
| q-dev-015 | vi- | model_specific | 2 | 0 | 1 | 1 | 1 | ok |
| q-dev-026 | vi- | symptom | 27 | 8 | 5 | 5 | 1 | ok |
| q-dev-029 | vi- | symptom | 17 | 0 | 2 | 2 | 1 | ok |
| q-dev-030 | vi- | symptom | 8 | 0 | 8 | 5 | 1 | ok |
| q-dev-035 | vi- | symptom | 19 | 7 | 1 | 1 | 1 | ok |
| q-dev-037 | vi- | symptom | 10 | 5 | 2 | 4 | 2 | ok |
| q-dev-038 | vi- | symptom | 7 | 0 | 2 | 1 | 1 | ok |
| q-dev-044 | vi- | symptom | 11 | 0 | 1 | 1 | 2 | ok |
| q-dev-046 | vi- | symptom | 3 | 0 | 1 | 1 | 1 | ok |
| q-dev-048 | vi- | symptom | 2 | 0 | 3 | 1 | 1 | ok |
| q-dev-050 | vi- | symptom | 6 | 0 | 5 | 2 | 1 | ok |
| q-dev-006 | vi- | error_code | 1 | 0 | 1 | 1 | 4 | low |
| q-dev-020 | vi- | ambiguous | 4 | 1 | 16 | 19 | 10 | low |
| q-dev-021 | vi- | symptom | 25 | 7 | 3 | 1 | 4 | low |
| q-dev-027 | vi- | symptom | 20 | 7 | 2 | 1 | 5 | low |
| q-dev-034 | vi- | symptom | 14 | 9 | 10 | 5 | 6 | low |
| q-dev-036 | vi- | symptom | 7 | 1 | 3 | 4 | 4 | low |
| q-dev-039 | vi- | symptom | 7 | 1 | 1 | 3 | 4 | low |
| q-dev-043 | vi- | symptom | 22 | 0 | 1 | 7 | 7 | low |
| q-dev-018 | vi- | ambiguous | 3 | 0 | 46 | 29 | 12 | ranked low |
| q-dev-025 | vi- | ambiguous | 4 | 0 | 5 | 12 | 41 | ranked low |
| q-dev-022 | vi- | symptom | 0 | 0 | – | – | – | no answer in the KB |
