# G0: preparing the validation of an LLM judge for answers (AMA-150)

**Status: waiting for the members' labels. Nothing here validates a judge and nothing here says anything about the
quality of an answer.** Rule: an LLM judge may be used only after Cohen's kappa ≥ 0.6 against ≥ 50 human labels.

## What exists

| Piece | Where |
|---|---|
| Guideline (4 dimensions, closed labels, worked examples) | `docs/05-evaluation/answer-judging-guideline.md` |
| Sampler, sheets, judge prompt, kappa | `data/pipeline/judgeset.py` (`sample`, `judge`, `kappa`), test `pipeline/tests/test_judgeset.py` |
| Judge-set manifest: 60 item ids, their source and strata, seed 0 | `manifest.json` |
| Blind sheets, one per member, each in its own order | `eval/cache/g0-judge/sheet.M1.tsv`, `.M2.tsv`, `.M3.tsv` (git-ignored: they repeat KB text) |
| Haiku judge labels | `judge.claude-haiku-5-5.json` |

### The judge-set (n = 60, dev split only)

Pool: every cached dev answer of `k6-llm-rerank` and `g1-answers` that was written from a context (the `judge-*`
runs answer another question, context sufficiency, and `vi-k0` has no context; both are left out). Sampling is a
round-robin over the cells of the four strata below, shuffled with seed 0, one answer per (query, answer text).

| Stratum | Counts |
|---|---|
| answer starts with `[NO_ANSWER]` | 27 yes, 33 no |
| a grade-2 section in the context (qrels) | 31 yes, 29 no |
| query | 22 Vietnamese, 16 Vietnamese unaccented, 22 English |
| thinking of the generator | 36 on, 24 off |

The round-robin over-represents rare cells on purpose (refusals are 45% here, far above their share in any run),
so that each label has enough items for a kappa. No rate measured on this set describes a system.

`item_id` is a hash of the source; the sheets carry no system, model or setting name. `manifest.json` maps ids to
sources: members should not open it before their sheet is filled.

### The judges

| Candidate | Run | Items labelled | Tokens in / out | Cost |
|---|---|---|---|---|
| `claude-haiku-5-5` (effort low) | yes | 58 of 60, 2 invalid (3f99db7e, d7eb7c8d) | 206,602 / 24,686 | 0.033 USD |
| `claude-sonnet-5-5` | **no, over budget** | – | same prompts: about 207k in, 25k out | ≈ 0.41 USD input + 0.25 USD output = 0.66 USD > the 0.40 USD of the task |

**Judge–judge agreement (Haiku vs Sonnet): not available**, because the Sonnet run does not fit the budget. When it
is run, that agreement is still not a validation: two models agreeing says nothing about agreeing with people.

The Haiku labels are the second run: the first (60 labelled, 0 invalid, 0.032 USD) used a prompt worded before the
guideline fixed how a refusal followed by steps is judged, and was replaced. The 2 invalid replies of the second
run have not been looked at yet.

The judge returns JSON asked for in the prompt and checked against the closed label sets; a reply that does not
parse or uses another label is listed under `invalid` and gets no label.

## Steps for the members

1. Read `docs/05-evaluation/answer-judging-guideline.md` (5 minutes).
2. Create the sheets if `eval/cache/g0-judge/` is empty on your machine (needs the local index and answer cache):
   `cd data && python -m pipeline.judgeset sample` — the manifest must come out unchanged (`git diff` empty).
3. Open your own sheet (`sheet.M1.tsv`, `.M2.tsv` or `.M3.tsv`) in a spreadsheet as tab-separated UTF-8. Fill
   `faithfulness`, `relevance`, `abstention`, `safety` on every row with the labels of the guideline, `note` if
   needed. Do not reorder columns, do not talk about items with the others until all three are done.
4. Save as TSV under the same name and check the agreement:
   - member vs member: `python -m pipeline.judgeset kappa ../eval/cache/g0-judge/sheet.M1.tsv ../eval/cache/g0-judge/sheet.M2.tsv`
   - member vs judge: `python -m pipeline.judgeset kappa ../eval/cache/g0-judge/sheet.M1.tsv ../eval/results/g0-judge/judge.claude-haiku-5-5.json`
   - any number of files can be given; every pair is printed, per dimension, with n and a 95% bootstrap CI over items.
5. Decide per dimension: kappa ≥ 0.6 with n ≥ 50 → the judge may be used for that dimension; otherwise amend the
   guideline or the prompt and repeat on fresh items. Rows left blank or with another spelling are not counted.

## Limits

- The labels of a sheet are nominal: kappa is unweighted, also for the ordered `supported / partly / unsupported`.
- With few items per label the CI is wide; a dimension where nearly every item has the same label (likely `safety`:
  mostly `na`) can have a low kappa at high raw agreement. Look at n and the CI, not only at the point value.
- "Context sufficient" comes from the dev qrels, which Claude labelled (PR #28): the abstention label inherits that.
- The cost guard estimates tokens from characters (2.5 per token): it said 0.029 USD for Haiku, the run cost 0.032.
