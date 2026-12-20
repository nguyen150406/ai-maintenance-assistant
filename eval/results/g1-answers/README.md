# g1-answers (G1, answer generation: prompt language, LLM, context size; RQ6)

**Status: answers generated with Claude Haiku 5.5 (2026-12-18), plus the O1 oracle-context run; waiting for the members' judgments.** The counts below need no judging; the quality metrics do.

- Question: with retrieval frozen, which system-prompt language, which LLM and how many sections in the context give answers that are grounded in the cited sections, and abstain when the context does not answer?
- Retrieval, fixed: the top k sections of the `k3-minilm-n50-bigram` run (`current-best` since 2026-12-18) on dev, read from the run file in this folder (nDCG@10 0.551). Every setting sees the same sections in the same order.
- Factors:
  - prompt language: `vi`, `en` (the same five rules in both; `data/pipeline/generate.py`, `PROMPTS`). The answer language follows the question in both.
  - context size k: 3, 5, 8 sections, each cut at 2,000 characters. k = 0 is the LLM-only baseline of the evaluation plan (M07.4).
  - LLM: `claude-haiku-5-5`, the team's choice for the app (2026-12-18), so the "other LLMs" step is dropped. Effort `low`, adaptive thinking (the model default). Haiku 5.5 rejects a temperature, so no sampling parameter is sent; a rerun is identical because the answers come from `eval/cache/llm`. `max_tokens` 4,096: the first run at 700 stopped 45 of 50 answers early (thinking counts against the limit), so it was discarded.
- Order: prompt × k (6 settings) + LLM-only (k = 0, `vi`): 7 settings × 50 answers to judge.
- What the harness counts without judging (result file `<tag>.gen.dev.json`):
  - abstentions (first line `[NO_ANSWER]`), and abstentions although a grade-2 section is in the context;
  - answers given although no section in the context has grade ≥ 1;
  - answers without a citation, citations of a passage number that does not exist;
  - the retrieval grade of every cited section (2, 1, 0, not judged).
  These counts narrow the grid. They are not answer quality: a citation of a grade-2 section can still support nothing the answer says.
- Primary metrics, from the members' judgments on the sheet the harness writes (`eval/cache/answers/<experiment>/<tag>.dev.sheet.tsv`): groundedness, citation precision and recall, correct and false abstention (evaluation plan, section 5). An LLM judge is allowed only after it agrees with at least 50 human judgments at kappa ≥ 0.6 (section 8).
- Decision rule: McNemar exact test for abstention, paired bootstrap for the rates, Holm across the settings compared; else the cheaper setting (smaller k, smaller model).
- Answers repeat KB text: the answers and the sheets stay in `eval/cache/answers/` (git-ignored). Only the counts are committed.
- Cost: 50 calls per setting, about 9 settings; with k = 8 a request is about 3,000–5,000 prompt tokens.

```bash
cd data   # ANTHROPIC_API_KEY in the environment (.env, git-ignored)
uv run python -m pipeline eval --experiment g1-answers --version kb-2026-12-10-53593f --system ../eval/systems/current-best.yaml
uv run --extra llm python -m pipeline generate --experiment g1-answers --system k3-minilm-n50-bigram \
    --version kb-2026-12-10-53593f --model claude-haiku-5-5 --prompt vi -k 5      # also: --prompt en, -k 3/8, -k 0
```

## Result (counts, no judging; dev, 50 queries)

| Setting | Abstained | … with a grade-2 section in context | Answered, no section ≥ 1 in context | No citation | Citations | Cited grade 2 / 1 / 0 | Latency p50 / p95 |
|---|---|---|---|---|---|---|---|
| vi, k = 0 (LLM only) | 0 | 0 | 50 | 50 | 0 | – | 6.7 / 10.0 s |
| vi, k = 3 | 15 | 5 | 1 | 0 | 116 | 69 / 22 / 25 | 4.9 / 7.7 s |
| vi, k = 5 | 15 | 7 | 1 | 0 | 160 | 93 / 35 / 32 | 5.5 / 8.1 s |
| vi, k = 8 | 11 | 4 | 0 | 0 | 215 | 119 / 56 / 40 | 6.1 / 9.4 s |
| en, k = 3 | 13 | 4 | 1 | 0 | 111 | 71 / 20 / 20 | 4.5 / 7.2 s |
| en, k = 5 | 15 | 6 | 1 | 0 | 170 | 95 / 37 / 38 | 5.5 / 7.7 s |
| en, k = 8 | 13 | 5 | 0 | 0 | 226 | 126 / 52 / 48 | 5.9 / 8.7 s |

- Every answer ended normally (`end_turn`); no refusal, no invalid citation. Tokens: 0.74 M in, 0.39 M out for the 7 settings, about 0.30 USD with the discarded run.
- What the counts suggest (not tested, not quality): with context the model abstains on 11–15 of 50 questions, and in 4–7 of them a section graded 2 was in the context, so some abstentions look too cautious; the members' sheets decide. Without context (k = 0) it answers every question and cites nothing, the risk the evaluation plan names for LLM-only.
- Latency is the whole call, thinking included, measured from this laptop with the six settings running at the same time, so it is an upper bound. It is above the app's budget; a setting with thinking off is worth timing before the app uses this model.
- Next: the members fill `eval/cache/answers/g1-answers/*.sheet.tsv` (groundedness, citations, abstention), then the decision rule above picks the prompt and k.

## Gate: the LLM's [NO_ANSWER] and the reranker score (dev, 2026-12-18, qrels 9e90df70)

- Question: should the app refuse on a low mMiniLM top score as well as on the LLM's own `[NO_ANSWER]`? G5 found the score alone weak with the restorer in front (AUROC 0.66, lower bound 0.49).
- Label per query, as in G5: sufficient = a grade-2 section in the top k given to the LLM (Claude's dev labels). Not answer quality.
- How: `pipeline gate --answers <G1 jsonl>` answers only when the LLM answered and the top score is at least a threshold (score quantiles 0–50 %; 0 % = the LLM alone). Reports: `gate-k3-minilm-n50-bigram-top{3,5,8}-dev.md` (prompt `vi`); the `en` prompt gives the same picture.

| Gate (prompt `vi`) | k = 3: answered / sufficient among answered / insufficient refused / sufficient refused | k = 5 | k = 8 |
|---|---|---|---|
| none | 100 % / 76 % / 0 of 12 / 0 of 38 | 100 % / 78 % / 0 of 11 / 0 of 39 | 100 % / 80 % / 0 of 10 / 0 of 40 |
| score only, 30 % refused | 70 % / 83 % / 6 of 12 / 9 of 38 | 70 % / 86 % / 6 of 11 / 9 of 39 | 70 % / 89 % / 6 of 10 / 9 of 40 |
| LLM `[NO_ANSWER]` only | 70 % / 94 % / 10 of 12 / 5 of 38 | 70 % / 91 % / 8 of 11 / 7 of 39 | 78 % / 92 % / 7 of 10 / 4 of 40 |
| LLM, then score ≥ 30 % quantile | 54 % / 96 % / 11 of 12 / 12 of 38 | 58 % / 90 % / 8 of 11 / 13 of 39 | 62 % / 90 % / 7 of 10 / 12 of 40 |

- **Reading: the LLM's own abstention is the better gate, and a score threshold on top adds little.** At about the same coverage (70–78 %) the LLM refuses more of the insufficient queries than the score does (7–10 against 6) and fewer of the sufficient ones (4–7 against 9). Adding the threshold refuses 0–1 more insufficient query and 6–8 more sufficient ones.
- So the app should keep `[NO_ANSWER]` as the gate and not add a score threshold now (descriptive, n = 50, no test; no threshold chosen on dev).
- Open: the 4–7 sufficient queries the LLM refuses. They may be right refusals (a grade-2 section that does not cover the whole question) or over-caution; the members' sheets decide. The 1–3 insufficient queries it still answers are the ones to read for invented answers.

## O1: oracle context (dev, 2026-12-18, qrels 9e90df70)

- Question: how much of G1's abstention and citation picture is retrieval, and how much is the LLM? Give Haiku the best context the labels allow and look at the same counts.
- Context: `oracle-qrels`, not a retrieval system. Per query, the sections judged ≥ 1 in the dev qrels, grade 2 first, then a fixed hash order (no system's ranking); the top 5 go to the LLM, prompt `vi`, as in the `vi, k = 5` setting. Run file `runs/dev/oracle-qrels-kb-2026-12-10-53593f.run`, record `oracle-qrels.dev.json`. Every dev query has a section ≥ 1, 48 of 50 a grade-2 one.

| Context (prompt `vi`, k = 5) | Abstained | … with a grade-2 section in context | Answered, no section ≥ 1 | No citation | Citations | Cited grade 2 / 1 / 0 | Latency p50 / p95 |
|---|---|---|---|---|---|---|---|
| `k3-minilm-n50-bigram` (G1) | 15 | 7 | 1 | 0 | 160 | 93 / 35 / 32 | 5.5 / 8.1 s |
| oracle | 8 | 7 | 0 | 0 | 202 | 173 / 29 / 0 | 6.5 / 9.4 s |

- Every answer ended normally (`end_turn`), no invalid citation. 0.13 M tokens in, 0.07 M out.
- **Reading: half of G1's abstentions are retrieval, the other half are the LLM.** With perfect context Haiku abstains on 8 questions instead of 15, all 8 among G1's 15 (`q-dev-018`, `019`, `023`, `026`, `027`, `033`, `040`, `047`), and 7 of those 8 had a grade-2 section in front of it. Those 7 are either right refusals (a grade-2 section that does not answer the whole question) or over-caution in the prompt's abstention rule; the members' sheet for this file decides which. If most are over-caution, the prompt is the fix, not retrieval.
- The retrieval side is the 7 abstentions that go away with better context, and the 32 citations of grade-0 sections that become 0: what a better reranker would buy in the answers (K5, F1).
- Descriptive, n = 50, no test. The oracle is an upper bound the app cannot reach; it is not a candidate.

## G5 judge: a separate sufficient-context call (AMA-143; dev, 2026-12-18, qrels 259ea690)

- Question: instead of the answer prompt's own `[NO_ANSWER]`, does a separate Haiku call that only judges whether the passages are sufficient make a better gate?
- How: `pipeline generate --prompt judge` (new): same context as G1 (top k of `k3-minilm-n50-bigram`), a prompt that asks only for `[NO_ANSWER]` or `[SUFFICIENT]`; effort low, adaptive thinking. Label as in G5: sufficient = a grade-2 section in the top k. Both gates counted on the same qrels.

| k | Gate | Answered | Sufficient among answered | Insufficient refused | Sufficient refused |
|---|---|---|---|---|---|
| 3 | judge | 84 % | 90 % | 8 of 12 | 0 of 38 |
| 3 | answer prompt `[NO_ANSWER]` (vi) | 70 % | 94 % | 10 of 12 | 5 of 38 |
| 5 | judge | 84 % | 90 % | 7 of 11 | 1 of 39 |
| 5 | answer prompt `[NO_ANSWER]` (vi) | 70 % | 91 % | 8 of 11 | 7 of 39 |
| 8 | judge | 86 % | 91 % | 6 of 10 | 1 of 40 |
| 8 | answer prompt `[NO_ANSWER]` (vi) | 78 % | 92 % | 7 of 10 | 4 of 40 |

- **Reading: the judge almost never refuses a sufficient context (0–1 against 4–7), and refuses 1–2 fewer insufficient ones.** It agrees with O1: the answer prompt is over-cautious, and a question that asks only about sufficiency is answered more like the labels.
- Cost: one more call per question, p50 1.3–1.5 s, p95 2.8–3.2 s, about 70–160 k prompt tokens per 50 questions. Run before the answer, it adds that time; run in parallel with it, it only decides whether to show the answer.
- Descriptive, n = 50, labels from retrieval grades (not answer quality). Next: the members' sheets for the 4–7 sufficient questions the answer prompt refuses; then choose between rewording the `[NO_ANSWER]` rule (AMA-166) and the judge.

## G1 on current-best, thinking off, and the AMA-166 prompt (dev, 2026-12-19, qrels d92a3874)

- Why: current-best is now `k6-haiku-n20` (nDCG@10 0.774), and G1/O1 left two open points: Haiku refuses with a grade-2 section in front of it (7 of 8 oracle abstentions), and the answer call is over the latency budget with thinking on.
- Settings, all Claude Haiku 5.5, effort low, k = 5, the same 50 dev queries:
  - context: the top 5 of `k6-haiku-n20` (run in `../k6-llm-rerank/`), and the O1 oracle context;
  - thinking: adaptive (default) or `--thinking disabled`;
  - prompt: `vi`, and `vi-partial` (new, AMA-166): the same as `vi` except the abstention rule. Passages written for all brands or for the device type may be used, saying so; a partial answer says what is missing; `[NO_ANSWER]` only when no passage is about the problem asked.
- Result files: `../k6-llm-rerank/k6-haiku-n20.claude-haiku-5-5.{vi,vi-partial}-k5-low[-nothink].gen.dev.json`, `oracle-qrels.claude-haiku-5-5.{vi,vi-partial}-k5-low[-nothink].gen.dev.json`. Answers and sheets in `eval/cache/answers/` (git-ignored).
- Label (as in G5): under current-best, 45 of 50 contexts hold a grade-2 section. Of the other 5, three are all grade 0 (`q-dev-018`, `020`, `031`) and two have grade-1 sections only (`q-dev-022`, `047`; the KB has no grade-2 section for them).

| Context | Prompt | Thinking | Abstained | … with a grade-2 section in context | Answered with all sections grade 0 | Cited grade 2 / 1 / 0 | Latency p50 / p95 |
|---|---|---|---|---|---|---|---|
| `k6-haiku-n20` | `vi` | adaptive | 9 | 7 | 2 (`018`, `020`) | 135 / 46 / 21 | 5.7 / 8.8 s |
| `k6-haiku-n20` | `vi` | off | 3 (`018`, `020`, `031`) | 0 | 0 | 137 / 45 / 21 | 3.3 / 5.2 s |
| `k6-haiku-n20` | `vi-partial` | adaptive | 0 | 0 | 3 | 144 / 46 / 26 | – |
| `k6-haiku-n20` | `vi-partial` | off | 2 | 0 | 2 | 144 / 45 / 28 | – |
| oracle | `vi` | adaptive (O1) | 8 | 7 | 0 | 173 / 29 / 0 | 6.5 / 9.4 s |
| oracle | `vi` | off | 5 | 4 | 0 | 173 / 29 / 0 | – |
| oracle | `vi-partial` | adaptive | 0 | 0 | 0 | 186 / 33 / 0 | – |
| oracle | `vi-partial` | off | 0 | 0 | 0 | 183 / 31 / 0 | – |

- Every answer ended normally (`end_turn`); no invalid citation; one answer without a citation (`vi`, thinking off). Latency is not `--live` and several settings ran at once: an upper bound. "–": runs made four at a time, not comparable. Cost of the eight new settings, from `eval/cache/llm/usage.jsonl`: about 0.26 USD (0.90 M tokens in, 0.34 M out).
- **Reading (counts, not quality; n = 50, no test):**
  - **With thinking off, `vi` on current-best refuses exactly the three contexts with no relevant section and nothing else.** *Correction (2026-12-20): this holds in 1 of 4 runs of the same setting. Over 4 runs it refuses 3 to 5 contexts; only 031 every time, and 017, 032, 045 (grade-2 context) once each: [`../g1-noise/README.md`](../g1-noise/README.md). Single-run refusal counts in this section are within that spread.* With thinking on it refuses 7 contexts that hold a grade-2 section (`019`, `023`, `026`, `027`, `033`, `040`, `041`: largely the same set it refuses on oracle context) and answers two all-grade-0 contexts. On these counts, thinking off is better as well as faster.
  - **`vi-partial` overshoots.** It removes the refusals of contexts with a grade-2 section, but also the refusals of contexts with nothing relevant: it answers 2–3 all-grade-0 contexts. It is not proposed. The over-caution of `vi` looks like a thinking effect more than a prompt effect.
  - On oracle context, thinking off still refuses 4 contexts with a grade-2 section (`018`, `019`, `032`, `033`; the fifth, `047`, has none in the KB). These, and the 7 refusals above, are what the members' sheets should check first.
- Proposal for the app (team decision, like K6): answer call = `vi` prompt, k = 5, thinking off. It also brings the turn closer to the budget: retrieval p95 4.66 s + answer p95 ≈ 5 s here (4.9 s measured `--live` in G1 latency).
- Gate on top (`pipeline gate --signal g5-score-signal/g5-minilm-stage --answers …`, reports `../k6-llm-rerank/gate-k6-haiku-n20-top5-dev-signal-g5-minilm-stage-answers-*.md`): with thinking off the LLM alone answers 94 %, 96 % of them sufficient, refusing 3 of 5 insufficient and 0 of 45 sufficient. A score threshold at the 10 % quantile adds 1 insufficient and 3 sufficient refusals. No threshold is chosen on dev.
