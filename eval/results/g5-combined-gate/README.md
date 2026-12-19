# G5 combined gate: score threshold, the LLM's own abstention, and the sufficient-context judge (AMA-144)

Status: three short passes on 2026-12-19. Numbers are final for what was run; the judge was run in two settings (thinking off, adaptive thinking) and every bullet below names the one it uses; the "Not done" list is real.

**Question.** When should the assistant refuse because its context holds no answer? Is any gate built from the mMiniLM top score and the Haiku sufficiency judge better than the LLM's own `[NO_ANSWER]`?

**Setup.**
- System: `k6-haiku-n20` (current-best), context = top 5. Label: insufficient = no grade-2 section in the top 5. Signal: top score of `g5-minilm-stage` (`../g5-score-signal/`, addendum).
- Real dev: 50 queries, 5 insufficient (018, 020, 022, 031, 047).
- **Synthetic negatives, "leave-relevant-out"** (`pipeline/leaveout.py`, `leave_relevant_out`): for each dev query, every section graded ≥ 1 is dropped from the system's list and from the signal's list; the next top 5 is the context, the top remaining mMiniLM score is the signal. No model run: the scores are those of the run files. Runs: `k6-haiku-n20-lro`, `g5-minilm-stage-lro` (this folder).
  - Restricted to sections judged grade 0 (`judged_only`): 0 of 250 context sections unjudged; shortest list 5. Without the restriction 14 of 250 sections in the new top 5 are unjudged (they could hold an answer), so the restricted lists are the ones used.
  - For 12 of the 50 queries the top mMiniLM section was already grade 0, so the signal is the same number as on the real list.
- Gates: (a) `score`: refuse when the top score is below a threshold; (b) `llm`: the answer starts with `[NO_ANSWER]` (prompt `vi`, k 5, effort low, thinking off); (c) `judge`: prompt `judge`, same setting; (d) `or`, (e) `and` of (a) and (c); (f) `band`: (a), and the judge decides within a band around the threshold. Decision function: `leaveout.refuse`.
- Added in the second pass: (g) `llm-or-judge`: refuse when the LLM abstains, otherwise ask the judge; and (a), (d), (f) with a capped threshold.
- Thresholds: leave one query out (its real and its synthetic instance together), the cut that maximises (insufficient refused) − (sufficient refused) on the other queries (Youden's J). Band half-width: half the standard deviation of the training scores (a fixed rule, not tuned). Capped threshold: the highest cut that refuses at most 5 % of the sufficient training queries.
- **Judge setting.** The tables below use the judge with thinking off (`judge-k5-low-nothink`). The judge measured in `../g1-answers/` (AMA-143) ran with adaptive thinking, on another system (`k3-minilm-n50-bigram`): a different setting. `compare(judge_setting="claude-haiku-5-5.{}-k5-low")` writes `gates-dev-judge-adaptive.md` for the adaptive judge when its runs exist.
- Reproduce: `leaveout.write("g5-combined-gate", "k6-llm-rerank/k6-haiku-n20", "k6-haiku-n20")`, the same for `g5-score-signal/g5-minilm-stage`; `pipeline generate --experiment g5-combined-gate --system k6-haiku-n20-lro --model claude-haiku-5-5 --prompt vi|judge -k 5 --thinking disabled`; `pipeline generate --experiment k6-llm-rerank --system k6-haiku-n20 --prompt judge ...`; `leaveout.compare()` writes `gates-dev.md`.

**Results** (`gates-dev.md`). Intervals: 95 % Wilson. "Judge calls" = extra LLM calls per query.

Real dev, 50 queries, 5 insufficient. Score AUROC 0.889 [0.775, 0.977] (from the addendum).

| Gate | Insufficient refused | 95 % CI | Sufficient refused | 95 % CI | Judge calls per query |
|---|---|---|---|---|---|
| (a) score | 4/5 | [0.38, 0.96] | 8/45 | [0.09, 0.31] | 0 |
| (b) LLM `[NO_ANSWER]` | 3/5 | [0.23, 0.88] | 0/45 | [0.00, 0.08] | 0 |
| (c) judge | 3/5 | [0.23, 0.88] | 1/45 | [0.00, 0.12] | 1.00 |
| (d) score OR judge | 4/5 | [0.38, 0.96] | 8/45 | [0.09, 0.31] | 0.76 |
| (e) score AND judge | 3/5 | [0.23, 0.88] | 1/45 | [0.00, 0.12] | 0.24 |
| (f) score, judge in the band | 3/5 | [0.23, 0.88] | 4/45 | [0.04, 0.21] | 0.32 |
| (g) LLM OR judge | 5/5 | [0.57, 1.00] | 1/45 | [0.00, 0.12] | 0.94 |
| (a) score, capped threshold | 1/5 | [0.04, 0.62] | 3/45 | [0.02, 0.18] | 0 |
| (d) OR, capped threshold | 3/5 | [0.23, 0.88] | 4/45 | [0.04, 0.21] | 0.92 |
| (f) band, capped threshold | 3/5 | [0.23, 0.88] | 1/45 | [0.00, 0.12] | 0.22 |

Real dev + leave-relevant-out, 100 instances of 50 queries, 55 insufficient, **50 of them synthetic**. Score AUROC 0.750 [0.690, 0.821] (bootstrap over queries, 1,000 resamples, seed 0, in `compare`; the same code gives the addendum's [0.775, 0.977] on real dev).

| Gate | Insufficient refused | 95 % CI | Sufficient refused | 95 % CI | Judge calls per query |
|---|---|---|---|---|---|
| (a) score | 41/55 | [0.62, 0.84] | 14/45 | [0.20, 0.46] | 0 |
| (b) LLM `[NO_ANSWER]` | 30/55 | [0.42, 0.67] | 0/45 | [0.00, 0.08] | 0 |
| (c) judge | 33/55 | [0.47, 0.72] | 1/45 | [0.00, 0.12] | 1.00 |
| (d) score OR judge | 50/55 | [0.80, 0.96] | 14/45 | [0.20, 0.46] | 0.45 |
| (e) score AND judge | 24/55 | [0.31, 0.57] | 1/45 | [0.00, 0.12] | 0.55 |
| (f) score, judge in the band | 37/55 | [0.54, 0.78] | 8/45 | [0.09, 0.31] | 0.32 |
| (g) LLM OR judge | 40/55 | [0.60, 0.83] | 1/45 | [0.00, 0.12] | 0.70 |
| (a) score, capped threshold | 15/55 | [0.17, 0.40] | 3/45 | [0.02, 0.18] | 0 |
| (d) OR, capped threshold | 41/55 | [0.62, 0.84] | 4/45 | [0.04, 0.21] | 0.82 |
| (f) band, capped threshold | 19/55 | [0.23, 0.48] | 1/45 | [0.00, 0.12] | 0.31 |

- On the 50 synthetic contexts alone: the LLM abstains on 27, the judge says insufficient on 30. The LLM answers 23, 21 of them with citations (all cited sections are grade 0 by construction). Whether those 23 answers are acceptable is **pending the members' sheets** (`eval/cache/answers/g5-combined-gate/*.sheet.tsv`); nothing here judges them.
- Cost of a judge call: about 2,150 prompt and 12 output tokens, about 0.0002 USD at the prices the other cards use; p50 0.63 s, p95 1.03 s, not official (three runs at once on a shared laptop, not `--live`). The score costs nothing.

**The judge with adaptive thinking** (`gates-dev-judge-adaptive.md`; the setting of AMA-143; answers unchanged). Only the rows that use the judge change:

| Gate | Real dev: insufficient refused | Real dev: sufficient refused | Dev + leave-relevant-out: insufficient refused | 95 % CI | Sufficient refused | 95 % CI | Judge calls per query |
|---|---|---|---|---|---|---|---|
| (c) judge | 2/5 | 0/45 | 48/55 | [0.76, 0.94] | 0/45 | [0.00, 0.08] | 1.00 |
| (d) score OR judge | 4/5 | 8/45 | 55/55 | [0.93, 1.00] | 14/45 | [0.20, 0.46] | 0.45 |
| (e) score AND judge | 2/5 | 0/45 | 34/55 | [0.49, 0.73] | 0/45 | [0.00, 0.08] | 0.55 |
| (g) LLM OR judge | 4/5 | 0/45 | 53/55 | [0.88, 0.99] | 0/45 | [0.00, 0.08] | 0.70 |
| (d) OR, capped threshold | 2/5 | 3/45 | 49/55 | [0.78, 0.95] | 3/45 | [0.02, 0.18] | 0.82 |

- On the 50 synthetic contexts the adaptive judge says insufficient on 46 (30 with thinking off); on real dev it refuses 2 queries, both insufficient (thinking off: 4, one of them sufficient).
- Cost per call: about 2,150 prompt and 180 output tokens, about 0.0003 USD at the prices the other cards use; p50 1.2–1.5 s, p95 2.4–2.6 s, not official (two runs at once, shared laptop, not `--live`).
- The judge's verdict depends on the thinking setting more than on any threshold here: 33/55 against 48/55 insufficient refused (paired test below).

**Paired tests** (exact McNemar over queries, two-sided, in both `gates-*.md` files; a query with a real and a synthetic instance counts once, for the gate that refuses more of them; p uncorrected). Dev + leave-relevant-out, the 55 insufficient instances:

| A against B | Queries where A refuses more | Where B refuses more | p |
|---|---|---|---|
| judge, thinking off, against the LLM | 9 | 5 | 0.42 |
| judge, adaptive, against the LLM | 22 | 3 | 0.0002 |
| LLM OR judge, thinking off, against the LLM | 9 | 0 | 0.0039 |
| LLM OR judge, adaptive, against the LLM | 22 | 0 | < 0.0001 |
| judge, adaptive, against judge, thinking off | 17 | 2 | 0.0007 |

- On the 45 sufficient queries no comparison has more than 1 discordant query (p = 1.0 each).
- On real dev alone (5 insufficient) no comparison has more than 2 discordant queries on either side (p ≥ 0.5 each): no significant difference on real queries.
- The four p values below 0.05 stay below it under Holm over the 12 tests of their file. They rest on the synthetic contexts.

**Reading.**
- Score gates, either judge setting: (a) and (d) refuse more sufficient queries than the LLM, 8/45 to 14/45 against 0/45. The score separates worse on the synthetic negatives (AUROC 0.750 against 0.889), which are near misses on the same topic, not off-topic questions.
- (d): 50/55 insufficient refused with the thinking-off judge, 55/55 with the adaptive one, at 14/45 sufficient refused in both (the score's own refusals).
- (e) and capped (f) hold sufficient refusals at 0–1/45 but refuse fewer insufficient contexts than the judge alone: 24/55 and 19/55 against 33/55 (thinking off), 34/55 and 22/55 against 48/55 (adaptive).
- (c) against (b), judge with thinking off: 33/55 against 30/55 insufficient refused, 1/45 against 0/45 sufficient refused, one more call per query. No significant difference (9 against 5 discordant queries, p = 0.42).
- (c) against (b), adaptive judge: 48/55 against 30/55 insufficient refused, 0/45 for both on sufficient ones (22 against 3 discordant queries, p = 0.0002).
- (g) against (b), judge with thinking off: 40/55 against 30/55 insufficient refused (all 5 real ones against 3; of the 10 added, 8 are synthetic), 1/45 against 0/45 sufficient refused, 0.70 judge calls per query (0.94 on real dev). As an OR it can only add refusals (9 queries, p = 0.0039).
- (g) against (b), adaptive judge: 53/55 against 30/55 insufficient refused (4 of the 5 real ones against 3), 0/45 for both on sufficient ones (22 queries, p < 0.0001).
- With the threshold capped at 5 % sufficient refusals in training, the score alone refuses 15/55 and still 3/45 sufficient ones on the held-out queries; (d) capped refuses 41/55 and 4/45. Neither is ahead of (g) on both counts.
- All recall figures other than the "/5" rows rest on synthetic negatives: 50 of the 55.

**Proposal for the team** (revised in the second pass). No gate built on the score threshold beats the LLM's own abstention: each refuses more sufficient contexts. The one candidate that adds refusals of insufficient contexts at almost no cost in sufficient ones is (g), the judge as a second check after an answer: +10 of 55 insufficient, +1 of 45 sufficient, one short extra call for 70 % of the queries. With the adaptive-thinking judge the same gate refuses 53/55 insufficient and 0/45 sufficient contexts, and the judge alone 48/55 and 0/45, against the LLM's 30/55 and 0/45. Proposed: keep `[NO_ANSWER]` as the gate now, add no score threshold, and treat the adaptive judge, alone (c) or after the answer (g), as the candidate to confirm on the members' labels and on real unanswerable queries before use (the rule of ≥ 50 human labels, kappa ≥ 0.6 still applies to the judge; on the 5 real insufficient queries the judge alone refuses 2 and (g) 4, so the gain is measured on synthetic contexts only).

**Limits.**
- Five real negatives. The synthetic ones are hard negatives by construction and make up 55 % of the combined set, against 10 % on real dev: rates on the combined set are not rates in use.
- Grades are Claude's labels, and the LLM and the judge are Claude Haiku: circular, as in K6.
- `judged_only` lists are short for some queries (shortest 5), so a context can come from deep ranks.
- The threshold criterion (Youden's J) is one choice; a cap on sufficient refusals would give other rows for (a), (d), (e), (f). The band rule is arbitrary.
- The judge ran with thinking off; the setting of the answer-latency card was not checked against this one.

**Not done.** `nodiac` variant; real unanswerable queries (the paired differences above are on synthetic contexts); `pipeline` subcommands for `leaveout.write` and `leaveout.compare` (called from Python for now).
