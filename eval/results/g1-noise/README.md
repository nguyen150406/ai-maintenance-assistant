# g1-noise: does the same answer setting abstain on the same queries when it is run again?

- Question: G1 reports the abstentions of a setting from one run. How much do they move when the identical prompts are sent again?
- Why it was run: G2 (`../g2-context/`, AMA-140 and AMA-141) compares context variants on abstentions, and a rerun of its baseline moved as many abstentions as the variants did.
- Setting: the one G1 proposes for the app (`../g1-answers/README.md`, "G1 on current-best, thinking off, and the AMA-166 prompt"): run of `k6-haiku-n20`, top 5 sections, Claude Haiku 5.5, prompt `vi`, effort low, thinking off. Dev, 50 queries; 45 contexts hold a grade-2 section.
- Runs: 4 of the same 50 prompts. Run 1 is the cached run that G1 reported. Runs 2 to 4 are live (`pipeline generate --live`, no cache), each in its own folder `live-1`, `live-2`, `live-3`.
- The client sends no temperature: Haiku 5.5 rejects sampling parameters (`data/pipeline/llm.py`). The cache replays the first answer of a request, so a setting looks deterministic until it is run with `--live`.
- Report: `noise-dev.md`, written by `pipeline noise` from the four named runs. Every number below is in it.

## Result (dev, n = 50, 4 runs)

| Run | Calls | Abstained | On | Of them with a grade-2 section in the context |
|---|---|---|---|---|
| 1 (G1's run) | cache | 3 | 018, 020, 031 | none |
| 2 (`live-1`) | live | 5 | 017, 018, 031, 045, 047 | 017, 045 |
| 3 (`live-2`) | live | 3 | 020, 031, 047 | none |
| 4 (`live-3`) | live | 5 | 018, 020, 031, 032, 047 | 032 |

Per query, over the 4 runs:

| Query | Abstained in | Grades of the 5 sections | Context |
|---|---|---|---|
| 031 | 4 of 4 | 0 0 0 0 0 | no relevant section |
| 018 | 3 of 4 | 0 0 0 0 0 | no relevant section |
| 020 | 3 of 4 | 0 0 0 0 0 | no relevant section |
| 047 | 3 of 4 | 1 1 1 0 0 | grade 1 only (the KB has no grade-2 section for it) |
| 017 | 1 of 4 | 2 2 2 2 1 | grade-2 sections |
| 032 | 1 of 4 | 2 1 2 2 2 | grade-2 sections |
| 045 | 1 of 4 | 2 2 2 2 1 | grade-2 sections |
| the other 43 | 0 of 4 | | 42 with a grade-2 section, 1 with grade 1 only (022) |

- **Always, never, sometimes.** 1 query abstains in every run (031), 43 in none, 6 in some. Of the 6, three have a grade-2 section in the context (017, 032, 045: once each) and three have none (018, 020, 047: three times each).
- **Between two runs** 2 or 4 abstention decisions differ (6 pairs: 4, 2, 2, 4, 4, 2), and no answer is identical. The word overlap of the two answers to one query is 0.47 to 0.50 on average (Jaccard of the word sets).
- **The count** is 3, 5, 3, 5.

## Reading

- **G1's sentence "with thinking off, `vi` on current-best refuses exactly the three contexts with no relevant section and nothing else" describes run 1 only.** It holds in 1 of the 4 runs.
  - All three all-grade-0 contexts are refused in 2 of the 4 runs (1 and 4). Run 2 answers 020 and run 3 answers 018.
  - No context with a grade-2 section is refused in 2 of the 4 runs (1 and 3). Run 2 refuses two (017, 045) and run 4 one (032).
- What stands in all four runs: this setting refuses 3 to 5 of the 50 queries, 031 every time, and at most 2 of the 45 contexts with a grade-2 section.
- **A difference of up to 4 abstention decisions between two single runs is within the spread of one setting.** This applies to every comparison in G1 and G2 that rests on one run per setting. It was measured for this setting only: the spread with thinking on, with `vi-partial` or with another k is not known.
- Whether a refusal or an answer is the better behaviour on the six queries that got both is a member judgment: pending the members' sheets. The sheets of the three live runs are next to their answers in `eval/cache/answers/g1-noise/live-{1,2,3}/`.

## Proposal (method, for the team)

- Report the abstentions of a generate setting from at least 3 live runs: the range of the count and, per query, in how many runs it abstained.
- Read the gate report of G1 (`../k6-llm-rerank/gate-k6-haiku-n20-top5-dev-signal-g5-minilm-stage-answers-vi-k5-low-nothink.md`: "refusing 3 of 5 insufficient and 0 of 45 sufficient") as one sample of this spread.

## Limits

- 4 runs of one setting, dev only, n = 50. A query that abstains once in 4 runs has an abstention rate that 4 runs cannot pin down; the 43 "never" queries may still abstain in a fifth run.
- Run 1 was made by the G1 experiment (its answer file is dated 2026-12-19 00:18 +07), run 2 at 23:52 the same day, runs 3 and 4 at 00:11 on 2026-12-20. A change on the provider's side in that day cannot be told apart from run-to-run variation; the three live runs differ among themselves as much as from run 1 (2 to 4 decisions).
- Runs 3 and 4 were made at the same time, two processes on one key.
- Abstention is read from the `[NO_ANSWER]` marker on the first line (`generate.read`). Nothing here says which answers are good.

## Cost and reproduction

- 150 live calls, 379,056 tokens in, 104,246 out: 0.090 USD at 0.10 / 0.50 USD per million tokens (from the three records; a live call is not written to `usage.jsonl`). All 150 answers ended normally (`end_turn`).
- A live run cannot be replayed. The report is rebuilt from the kept answers (`eval/cache/answers/`, git-ignored):

```bash
cd data
T=k6-haiku-n20.claude-haiku-5-5.vi-k5-low-nothink
# one more run: copy k6-haiku-n20.dev.json and runs/ into a new folder live-N, then
uv run --extra llm python -m pipeline generate --experiment g1-noise/live-N --system k6-haiku-n20 --model claude-haiku-5-5 \
  --prompt vi -k 5 --effort low --thinking disabled --live
# the report, from named runs only
uv run python -m pipeline noise --experiment g1-noise \
  --runs k6-llm-rerank/$T g1-noise/live-1/$T g1-noise/live-2/$T g1-noise/live-3/$T
```
