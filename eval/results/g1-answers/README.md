# g1-answers (G1, answer generation: prompt language, LLM, context size; RQ6)

**Status: answers generated with Claude Haiku 5.5 (2026-12-18); waiting for the members' judgments.** The counts below need no judging; the quality metrics do.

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
