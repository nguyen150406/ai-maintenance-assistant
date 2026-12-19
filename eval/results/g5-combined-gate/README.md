# G5 combined gate: score threshold, the LLM's own abstention, and the sufficient-context judge (AMA-144)

Status: first pass, written against a deadline (2026-12-19). Numbers are final for what was run; the "Not done" list is real.

**Question.** When should the assistant refuse because its context holds no answer? Is any gate built from the mMiniLM top score and the Haiku sufficiency judge better than the LLM's own `[NO_ANSWER]`?

**Setup.**
- System: `k6-haiku-n20` (current-best), context = top 5. Label: insufficient = no grade-2 section in the top 5. Signal: top score of `g5-minilm-stage` (`../g5-score-signal/`, addendum).
- Real dev: 50 queries, 5 insufficient (018, 020, 022, 031, 047).
- **Synthetic negatives, "leave-relevant-out"** (`pipeline/leaveout.py`, `leave_relevant_out`): for each dev query, every section graded ≥ 1 is dropped from the system's list and from the signal's list; the next top 5 is the context, the top remaining mMiniLM score is the signal. No model run: the scores are those of the run files. Runs: `k6-haiku-n20-lro`, `g5-minilm-stage-lro` (this folder).
  - Restricted to sections judged grade 0 (`judged_only`): 0 of 250 context sections unjudged; shortest list 5. Without the restriction 14 of 250 sections in the new top 5 are unjudged (they could hold an answer), so the restricted lists are the ones used.
  - For 12 of the 50 queries the top mMiniLM section was already grade 0, so the signal is the same number as on the real list.
- Gates: (a) `score`: refuse when the top score is below a threshold; (b) `llm`: the answer starts with `[NO_ANSWER]` (prompt `vi`, k 5, effort low, thinking off); (c) `judge`: prompt `judge`, same setting; (d) `or`, (e) `and` of (a) and (c); (f) `band`: (a), and the judge decides within a band around the threshold. Decision function: `leaveout.refuse`.
- Thresholds: leave one query out (its real and its synthetic instance together), the cut that maximises (insufficient refused) − (sufficient refused) on the other queries (Youden's J). Band half-width: half the standard deviation of the training scores (a fixed rule, not tuned).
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

Real dev + leave-relevant-out, 100 instances of 50 queries, 55 insufficient, **50 of them synthetic**. Score AUROC 0.750 [0.690, 0.815] (bootstrap over queries, 1,000 resamples, seed 0, one-off script, not yet in `compare`).

| Gate | Insufficient refused | 95 % CI | Sufficient refused | 95 % CI | Judge calls per query |
|---|---|---|---|---|---|
| (a) score | 41/55 | [0.62, 0.84] | 14/45 | [0.20, 0.46] | 0 |
| (b) LLM `[NO_ANSWER]` | 30/55 | [0.42, 0.67] | 0/45 | [0.00, 0.08] | 0 |
| (c) judge | 33/55 | [0.47, 0.72] | 1/45 | [0.00, 0.12] | 1.00 |
| (d) score OR judge | 50/55 | [0.80, 0.96] | 14/45 | [0.20, 0.46] | 0.45 |
| (e) score AND judge | 24/55 | [0.31, 0.57] | 1/45 | [0.00, 0.12] | 0.55 |
| (f) score, judge in the band | 37/55 | [0.54, 0.78] | 8/45 | [0.09, 0.31] | 0.32 |

- On the 50 synthetic contexts alone: the LLM abstains on 27, the judge says insufficient on 30. The LLM answers 23, 21 of them with citations (all cited sections are grade 0 by construction). Whether those 23 answers are acceptable is **pending the members' sheets** (`eval/cache/answers/g5-combined-gate/*.sheet.tsv`); nothing here judges them.
- Cost of a judge call: about 2,150 prompt and 12 output tokens, about 0.0002 USD at the prices the other cards use; p50 0.63 s, p95 1.03 s, not official (three runs at once on a shared laptop, not `--live`). The score costs nothing.

**Reading.**
- Every gate that uses the score refuses more sufficient queries than the LLM does: 8/45 to 14/45 for (a) and (d), against 0/45. The score separates worse on the synthetic negatives (AUROC 0.750 against 0.889), which are near misses on the same topic, not off-topic questions.
- (d) refuses the most insufficient contexts (50/55) at the price of 14/45 sufficient ones. (e) and (c) keep sufficient refusals at 1/45 and refuse 24/55 and 33/55.
- (c) against (b): 33/55 against 30/55 insufficient refused, 1/45 against 0/45 sufficient refused, for one more call per query. The intervals overlap almost entirely; no paired test was run. No difference shown.
- All recall figures other than the "/5" rows rest on synthetic negatives: 50 of the 55.

**Proposal for the team.** On these numbers no gate tested beats the LLM's own abstention: none refuses more insufficient contexts without refusing more sufficient ones. Proposed: keep `[NO_ANSWER]` as the only gate for now, add no score threshold, and take the judge up again once the members' labels exist (the rule of ≥ 50 human labels, kappa ≥ 0.6 still applies to the judge). If the team values recall over coverage, (d) is the option to discuss, with its 14/45 sufficient refusals in view.

**Limits.**
- Five real negatives. The synthetic ones are hard negatives by construction and make up 55 % of the combined set, against 10 % on real dev: rates on the combined set are not rates in use.
- Grades are Claude's labels, and the LLM and the judge are Claude Haiku: circular, as in K6.
- `judged_only` lists are short for some queries (shortest 5), so a context can come from deep ranks.
- The threshold criterion (Youden's J) is one choice; a cap on sufficient refusals would give other rows for (a), (d), (e), (f). The band rule is arbitrary.
- The judge ran with thinking off; the setting of the answer-latency card was not checked against this one.

**Not done.** `nodiac` variant; LLM abstention OR judge; a threshold chosen under a cap on sufficient refusals; the AUROC bootstrap inside `compare`; `pipeline` subcommands for `leaveout.write` and `leaveout.compare` (called from Python for now).
