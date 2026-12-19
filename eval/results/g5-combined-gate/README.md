# G5 combined gate: score threshold, the LLM's own abstention, and the sufficient-context judge (AMA-144)

Status: passes on 2026-12-19 and 2026-12-20. Every number below is in `gates-dev.md` or `gates-dev.nodiac.md`, written by one committed command (see "Reproduce"). The judge was run in two settings (thinking off, adaptive thinking); every row names the one it uses.

**Question.** When should the assistant refuse because its context holds no answer? Is any gate built from the mMiniLM top score and the Haiku sufficiency judge better than the LLM's own `[NO_ANSWER]`?

## Setup

- System: `k6-haiku-n20` (current-best), context = top 5. Label: insufficient = no grade-2 section in the top 5 (from the qrels, never from the answers). Signal: top score of `g5-minilm-stage` (`../g5-score-signal/`, addendum).
- Real dev: 50 queries, 5 insufficient (018, 020, 022, 031, 047). `nodiac`: the 29 Vietnamese queries without diacritics, 3 insufficient (018, 020, 022).
- **Synthetic negatives, "leave-relevant-out"** (`pipeline/leaveout.py`, `leave_relevant_out`): for each query, every section graded ≥ 1 is dropped from the system's list and from the signal's list; the next top 5 is the context, the top remaining mMiniLM score is the signal. No model run: order and scores are those of the run files. Runs `k6-haiku-n20-lro`, `g5-minilm-stage-lro` and their `.nodiac` copies (this folder; the `*-lro.*.json` records hold the figures below).
  - Restricted to sections judged grade 0 (`judged_only`): 0 unjudged sections in any new top 5. Without the restriction 14 of 250 (dev) and 10 of 145 (nodiac) would be unjudged and could hold an answer. Shortest list 5 (dev), 6 (nodiac); the 5th context section comes from source rank 11.5 at the median, 49 at most.
  - When the real top 5 already holds no section graded ≥ 1, the leave-relevant-out top 5 is the real one: 3 dev queries (018, 020, 031), 1 nodiac query (020). `compare` counts such a list once, as real, so the combined set is 97 instances on dev (not 100) and 57 on nodiac (not 58).
  - For 12 of the 50 dev queries the top mMiniLM section was already grade 0, so the signal is the same number as on the real list.
- Gates (decision function `leaveout.refuse`): (a) `score`: refuse below a threshold; (b) `llm`: the answer starts with `[NO_ANSWER]` (prompt `vi`, k 5, effort low, thinking off); (c) `judge`: prompt `judge`, k 5, effort low, thinking off or adaptive; (d) `or`, (e) `and` of (a) and (c); (f) `band`: (a), and the judge decides within a band around the threshold; (g) `llm-or-judge`: refuse when the LLM abstains, otherwise ask the judge.
- Thresholds: leave one query out (its real and its synthetic instance together), the cut that maximises (insufficient refused) − (sufficient refused) on the other queries (Youden's J). Band half-width: half the standard deviation of the training scores (a fixed rule, not tuned). Capped rows: the highest cut that refuses at most 5 % of the sufficient training queries.
- Statistics: 95 % Wilson intervals over instances; score AUROC with a bootstrap over queries (1,000 resamples, seed 0; the same code gives the addendum's [0.775, 0.977] on real dev); exact McNemar over queries (a query with a real and a synthetic instance counts once, for the gate that refuses more of them), Holm over the 16 (dev) or 10 (nodiac) tests of a table.
- **Judge setting.** The judge measured in `../g1-answers/` (AMA-143) ran with adaptive thinking on another system (`k3-minilm-n50-bigram`). Here both settings run on `k6-haiku-n20`.

## Results, dev (`gates-dev.md`)

Real dev, 50 queries, 5 insufficient. Score AUROC 0.889 [0.775, 0.977].

| Gate | Insufficient refused | 95 % CI | Sufficient refused | 95 % CI | Judge calls per query |
|---|---|---|---|---|---|
| (a) score | 4/5 | [0.38, 0.96] | 8/45 | [0.09, 0.31] | 0 |
| (b) LLM `[NO_ANSWER]` | 3/5 | [0.23, 0.88] | 0/45 | [0.00, 0.08] | 0 |
| (c) judge, thinking off | 3/5 | [0.23, 0.88] | 1/45 | [0.00, 0.12] | 1.00 |
| (c) judge, adaptive | 2/5 | [0.12, 0.77] | 0/45 | [0.00, 0.08] | 1.00 |
| (d) score OR judge, either setting | 4/5 | [0.38, 0.96] | 8/45 | [0.09, 0.31] | 0.76 |
| (e) score AND judge, thinking off | 3/5 | [0.23, 0.88] | 1/45 | [0.00, 0.12] | 0.24 |
| (e) score AND judge, adaptive | 2/5 | [0.12, 0.77] | 0/45 | [0.00, 0.08] | 0.24 |
| (f) band, thinking off | 3/5 | [0.23, 0.88] | 4/45 | [0.04, 0.21] | 0.32 |
| (f) band, adaptive | 2/5 | [0.12, 0.77] | 3/45 | [0.02, 0.18] | 0.32 |
| (g) LLM OR judge, thinking off | 5/5 | [0.57, 1.00] | 1/45 | [0.00, 0.12] | 0.94 |
| (g) LLM OR judge, adaptive | 4/5 | [0.38, 0.96] | 0/45 | [0.00, 0.08] | 0.94 |
| (a) score, capped | 1/5 | [0.04, 0.62] | 3/45 | [0.02, 0.18] | 0 |

Per query: 031 is refused by every LLM and judge run; 018 and 020 (all grade 0) by the LLM only (020 not in its second run); 022 (grade 1 only) by the thinking-off judge only; 047 (grade 1 only) by both judges and the LLM's second run, not its first. Table at the end of the real section of `gates-dev.md`.

Real dev + leave-relevant-out: 97 instances of 50 queries, 52 insufficient, **47 of them synthetic**. Score AUROC 0.742 [0.685, 0.810].

| Gate | Insufficient refused | 95 % CI | Sufficient refused | 95 % CI | Judge calls per query |
|---|---|---|---|---|---|
| (a) score | 38/52 | [0.60, 0.83] | 14/45 | [0.20, 0.46] | 0 |
| (b) LLM `[NO_ANSWER]` | 27/52 | [0.39, 0.65] | 0/45 | [0.00, 0.08] | 0 |
| (c) judge, thinking off | 32/52 | [0.48, 0.74] | 1/45 | [0.00, 0.12] | 1.00 |
| (c) judge, adaptive | 47/52 | [0.79, 0.96] | 0/45 | [0.00, 0.08] | 1.00 |
| (d) score OR judge, thinking off | 47/52 | [0.79, 0.96] | 14/45 | [0.20, 0.46] | 0.46 |
| (d) score OR judge, adaptive | 52/52 | [0.93, 1.00] | 14/45 | [0.20, 0.46] | 0.46 |
| (e) score AND judge, thinking off | 23/52 | [0.32, 0.58] | 1/45 | [0.00, 0.12] | 0.54 |
| (e) score AND judge, adaptive | 33/52 | [0.50, 0.75] | 0/45 | [0.00, 0.08] | 0.54 |
| (f) band, thinking off | 35/52 | [0.54, 0.78] | 8/45 | [0.09, 0.31] | 0.32 |
| (f) band, adaptive | 39/52 | [0.62, 0.85] | 8/45 | [0.09, 0.31] | 0.32 |
| (g) LLM OR judge, thinking off | 37/52 | [0.58, 0.82] | 1/45 | [0.00, 0.12] | 0.72 |
| (g) LLM OR judge, adaptive | 50/52 | [0.87, 0.99] | 0/45 | [0.00, 0.08] | 0.72 |
| (a) score, capped | 14/52 | [0.17, 0.40] | 3/45 | [0.02, 0.18] | 0 |
| (d) OR, thinking off, capped | 40/52 | [0.64, 0.86] | 4/45 | [0.04, 0.21] | 0.82 |
| (d) OR, adaptive, capped | 48/52 | [0.82, 0.97] | 3/45 | [0.02, 0.18] | 0.82 |
| (f) band, thinking off, capped | 18/52 | [0.23, 0.48] | 1/45 | [0.00, 0.12] | 0.30 |
| (f) band, adaptive, capped | 21/52 | [0.28, 0.54] | 0/45 | [0.00, 0.08] | 0.30 |

- On the 50 leave-relevant-out lists (the 3 that equal the real list included) the LLM abstains on 27, the thinking-off judge says insufficient on 30, the adaptive one on 46. The LLM answers 23, 21 of them with citations, all to grade-0 sections by construction. Whether those 23 answers are acceptable is **pending the members' sheets** (`eval/cache/answers/g5-combined-gate/*.sheet.tsv`); nothing here judges them.
- Cost and latency per call (`gates-dev.md`, first table): LLM answer about 2,440 prompt and 600 output tokens, 0.00054 USD; judge with thinking off about 2,150 and 12, 0.00022 USD, p50 0.62 s, p95 1.0 s; adaptive judge about 2,150 and 177, 0.00030 USD, p50 1.2–1.5 s, p95 2.4–2.6 s. Latency is not official (several runs at once on a shared laptop, not `--live` for the first runs). The score costs nothing.

**Paired tests, dev + leave-relevant-out, the 52 insufficient instances** (`gates-dev.md`):

| A against B | Queries where A refuses more | Where B refuses more | p | p, Holm (16 tests) |
|---|---|---|---|---|
| (c) judge, thinking off, against (b) LLM | 9 | 5 | 0.42 | 1.0 |
| (c) judge, adaptive, against (b) LLM | 22 | 3 | 0.0002 | 0.0023 |
| (g) LLM OR judge, thinking off, against (b) LLM | 9 | 0 | 0.0039 | 0.051 |
| (g) LLM OR judge, adaptive, against (b) LLM | 22 | 0 | < 0.0001 | < 0.0001 |
| (c) judge, adaptive, against (c) judge, thinking off | 17 | 2 | 0.0007 | 0.010 |

- On the 45 sufficient queries no comparison has more than 1 discordant query (p = 1.0 each).
- On real dev alone (5 insufficient) no comparison has more than 2 discordant queries on either side (p ≥ 0.5 each): no significant difference on real queries.
- Three differences stay below 0.05 under Holm, all with the adaptive judge; (g) with the thinking-off judge does not (0.051). All three rest on the synthetic contexts.

## Results, nodiac (`gates-dev.nodiac.md`)

Real nodiac, 29 queries, 3 insufficient; score AUROC 0.846 [0.678, 1.000]. Nodiac + leave-relevant-out: 57 instances, 31 insufficient (28 synthetic); score AUROC 0.699 [0.616, 0.789].

| Gate | Real: insufficient refused | Real: sufficient refused | + LRO: insufficient refused | 95 % CI | + LRO: sufficient refused | 95 % CI |
|---|---|---|---|---|---|---|
| (a) score | 2/3 | 7/26 | 25/31 | [0.64, 0.91] | 13/26 | [0.32, 0.68] |
| (b) LLM `[NO_ANSWER]` | 0/3 | 0/26 | 10/31 | [0.19, 0.50] | 0/26 | [0.00, 0.13] |
| (c) judge, thinking off | 1/3 | 0/26 | 11/31 | [0.21, 0.53] | 0/26 | [0.00, 0.13] |
| (c) judge, adaptive | 1/3 | 0/26 | 26/31 | [0.67, 0.93] | 0/26 | [0.00, 0.13] |
| (d) score OR judge, adaptive | 2/3 | 7/26 | 31/31 | [0.89, 1.00] | 13/26 | [0.32, 0.68] |
| (e) score AND judge, adaptive | 1/3 | 0/26 | 20/31 | [0.47, 0.79] | 0/26 | [0.00, 0.13] |
| (g) LLM OR judge, thinking off | 1/3 | 0/26 | 14/31 | [0.29, 0.62] | 0/26 | [0.00, 0.13] |
| (g) LLM OR judge, adaptive | 1/3 | 0/26 | 27/31 | [0.71, 0.95] | 0/26 | [0.00, 0.13] |
| (a) score, capped | 0/3 | 2/26 | 3/31 | [0.03, 0.25] | 2/26 | [0.02, 0.24] |

- Without diacritics the LLM abstains less: 0 of the 3 real insufficient queries (3 of 5 on dev) and 10 of the 29 synthetic lists (27 of 50 on dev). The judges do not follow that drop: the adaptive judge says insufficient on 25 of the 29 synthetic lists.
- Paired tests (31 insufficient instances, Holm over 10): adaptive judge against the LLM 16 against 1 discordant queries, p 0.0003 (Holm 0.0025); (g) adaptive against the LLM 16 against 0, p < 0.0001 (Holm 0.0003); adaptive against thinking-off judge 16 against 1, p 0.0003 (Holm 0.0025); thinking-off judge against the LLM 4 against 3, p 1.0; (g) thinking off against the LLM 4 against 0, p 0.125 (Holm 0.875). Sufficient: no discordant query. Real nodiac alone: at most 1 discordant query, p = 1.0.
- The score refuses half the sufficient nodiac contexts on the combined set (13/26) and 7/26 on real nodiac.

## Noise: one run of each setting, and one rerun

- The rows above come from one run of each setting (the cached first run). The answer setting is not stable: four runs of the identical `vi` baseline on dev abstain on 3, 5, 3 and 5 queries (`../g1-noise/` on branch `feat/AMA-140-g2-context`).
- Second, live runs here (`*-r2*`, `--live`, same contexts), dev real + leave-relevant-out, 100 instances: the LLM's `[NO_ANSWER]` changes on 7 (real 020 and 047; synthetic 019, 020, 036, 046, 047), the adaptive judge on 1 (synthetic 019). On the 97 deduplicated instances: 6 and 1, none of them on a sufficient query.
- With the second runs: (b) 29/52 instead of 27/52, (c) adaptive 46/52 instead of 47/52, (g) adaptive 49/52 instead of 50/52, all at 0/45 sufficient; on real dev (g) adaptive refuses 3/5 instead of 4/5. First against second run: p = 1.0 for each (`gates-dev.md`, last rows of both McNemar tables).
- So a difference of 2 or 3 insufficient refusals between the LLM rows is within the noise of one rerun; the adaptive judge's 22-query lead over the LLM is not.

## Reading

- Score gates, either judge setting: (a) and (d) refuse more sufficient queries than the LLM, 8/45 to 14/45 against 0/45 on dev, 7/26 to 13/26 against 0/26 on nodiac. The score separates worse on the synthetic negatives (AUROC 0.742 against 0.889 on dev, 0.699 against 0.846 on nodiac), which are near misses on the same topic, not off-topic questions.
- (e) and capped (f) hold sufficient refusals at 0–1/45 but refuse fewer insufficient contexts than the judge alone (dev: 23/52 and 18/52 against 32/52 thinking off; 33/52 and 21/52 against 47/52 adaptive).
- (c) against (b), judge with thinking off: 32/52 against 27/52, 1/45 against 0/45 sufficient, one more call per query; no significant difference (p 0.42; nodiac p 1.0).
- (c) and (g) against (b), adaptive judge: 47/52 and 50/52 against 27/52 insufficient refused, 0/45 sufficient for all three (Holm p 0.0023 and < 0.0001); on nodiac 26/31 and 27/31 against 10/31, 0/26 sufficient.
- On the real insufficient queries the gain is not shown: on dev the adaptive judge refuses 2 of 5 and (g) 4 of 5 (3 in its second run) against the LLM's 3; on nodiac 1 of 3 against 0.
- All recall figures other than the "/5" and "/3" columns rest on synthetic negatives: 47 of 52 (dev) and 28 of 31 (nodiac).

## Proposal for the team

No gate built on the score threshold beats the LLM's own abstention: each refuses more sufficient contexts. The adaptive-thinking judge, alone (c) or as a second check after the answer (g), refuses far more of the synthetic insufficient contexts than `[NO_ANSWER]` at no measured cost in sufficient ones (dev 47–50/52 against 27/52, nodiac 26–27/31 against 10/31, all 0 sufficient), for about 0.0003 USD and 1.2–1.5 s per call. Proposed: keep `[NO_ANSWER]` as the gate now, add no score threshold, and treat the adaptive judge as the candidate to confirm on the members' labels and on real unanswerable queries before use. The judge is an LLM judge, so the rule of ≥ 50 human labels with kappa ≥ 0.6 applies before it gates anything; the decision is **pending the members**.

## Limits

- Five real negatives on dev, three on nodiac. The synthetic ones are hard negatives by construction; insufficient instances make up 54 % of the combined dev set against 10 % of real dev: rates on the combined set are not rates in use.
- Grades are Claude's labels, and the LLM and the judge are Claude Haiku: circular, as in K6.
- `judged_only` lists are short for some queries (shortest 5), so a context can come from deep ranks (up to source rank 49).
- The threshold criterion (Youden's J) and the 5 % cap are two choices; the band rule is arbitrary.
- One run per setting, one rerun for the LLM and the adaptive judge on dev only; the thinking-off judge and nodiac were not rerun.
- Latency is not official (shared laptop, parallel runs).

## Reproduce

From `data/`, with `PY` the project Python:

```bash
"$PY" -m pipeline lro --experiment g5-combined-gate --source k6-llm-rerank/k6-haiku-n20 --repeat r2
"$PY" -m pipeline lro --experiment g5-combined-gate --source g5-score-signal/g5-minilm-stage
"$PY" -m pipeline lro --experiment g5-combined-gate --source k6-llm-rerank/k6-haiku-n20 --variant nodiac
"$PY" -m pipeline lro --experiment g5-combined-gate --source g5-score-signal/g5-minilm-stage --variant nodiac
# for S in k6-haiku-n20 k6-haiku-n20-lro, with and without --variant nodiac:
"$PY" -m pipeline generate --experiment g5-combined-gate --system $S --model claude-haiku-5-5 --prompt vi --thinking disabled
"$PY" -m pipeline generate --experiment g5-combined-gate --system $S --model claude-haiku-5-5 --prompt judge --thinking disabled
"$PY" -m pipeline generate --experiment g5-combined-gate --system $S --model claude-haiku-5-5 --prompt judge
# second runs, dev only, for S in k6-haiku-n20-r2 k6-haiku-n20-lro-r2: the vi and the adaptive judge commands with --live
"$PY" -m pipeline gates --collect                 # decisions.dev.json from the listed answer files, then gates-dev.md
"$PY" -m pipeline gates --variant nodiac          # gates-dev.nodiac.md
```

`gates` reads only committed files (runs, qrels, `decisions.dev.json`, the `*.gen.dev.json` records); `--collect` reads the answer files named in `leaveout.RUNS` and stops if one is missing.

**Not done.** Real unanswerable queries (every significant difference above is on synthetic contexts); members' labels of the answers to synthetic contexts.
