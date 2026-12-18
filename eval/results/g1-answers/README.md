# g1-answers (G1, answer generation: prompt language, LLM, context size; RQ6)

**Status: not run.** The harness (`pipeline generate`) is built and tested with a fake LLM transport. The machine it was built on has no `GROQ_API_KEY`, and the quality metrics need the members' judgments.

- Question: with retrieval frozen, which system-prompt language, which LLM and how many sections in the context give answers that are grounded in the cited sections, and abstain when the context does not answer?
- Retrieval, fixed: the top k sections of the `hybrid-e5-small` run (`current-best`) on dev, read from the run file of an experiment folder. Every setting sees the same sections in the same order.
- Factors:
  - prompt language: `vi`, `en` (the same five rules in both; `data/pipeline/generate.py`, `PROMPTS`). The answer language follows the question in both.
  - context size k: 3, 5, 8 sections, each cut at 2,000 characters. k = 0 is the LLM-only baseline of the evaluation plan (M07.4).
  - LLM: the candidates are fixed here from the provider's model list on the day of the run, with their rate limits read from `eval/cache/llm/usage.jsonl`. Temperature 0, `max_tokens` 700.
- Order: prompt × k with one LLM first (6 settings + LLM-only); then the other LLMs at the best prompt and k. This keeps the judging load at about 9 settings × 50 answers.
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
cd data
uv run python -m pipeline eval --experiment g1-answers --version kb-2026-12-10-53593f --system ../eval/systems/hybrid-e5-small.yaml
uv run python -m pipeline generate --experiment g1-answers --system hybrid-e5-small --version kb-2026-12-10-53593f \
    --model <llm id> --prompt vi -k 5
```

- Result (after the run): —
