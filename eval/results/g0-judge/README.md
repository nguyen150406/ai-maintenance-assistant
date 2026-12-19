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
| `claude-haiku-5-5` (effort low) | yes | 60 of 60, 0 invalid | 212,680 / 24,687 | 0.0336 USD |
| `claude-sonnet-5-5` | **no, over budget** | – | same prompts: about 207k in, 25k out | ≈ 0.41 USD input + 0.25 USD output = 0.66 USD > the 0.40 USD of the task |

**Judge–judge agreement (Haiku vs Sonnet): not available**, because the Sonnet run does not fit the budget. When it
is run, that agreement is still not a validation: two models agreeing says nothing about agreeing with people.

Two replies of an earlier run did not parse (`3f99db7e`, `d7eb7c8d`): Haiku wrote one JSON object, then "Wait, the
answer should be only one JSON object. Corrected reply:" and a second object, and the parser read from the first
brace to the last. `parse` now reads the last object of a reply (test added). In both replies the two objects
differed in the `abstention` label, on a refusal followed by steps.

**The manifest changed on 2026-12-19, 23:54**: `sample` was run again and came out different (22 of 60 items
kept, 38 new), because the pool is whatever answer files are in the shared `eval/cache/answers` and new ones had
appeared there. Manifest, template, cache sheets and the Haiku labels in this folder all belong to the new sample.
Until the sampler is pinned to a fixed list of source files, **do not run `sample` again**: the committed
manifest is the reference.

The judge returns JSON asked for in the prompt and checked against the closed label sets; a reply that does not
parse or uses another label is listed under `invalid` and gets no label.

## Steps for the members

1. Read `docs/05-evaluation/answer-judging-guideline.md` (5 minutes).
2. Create the sheets if `eval/cache/g0-judge/` is empty on your machine (needs the local index and answer cache):
   `cd data && python -m pipeline.judgeset sample`, then `git diff eval/results/g0-judge/manifest.json` must be
   empty. If it is not, stop and restore the manifest: your cache holds other answer files (see above).
   `sheet.template.tsv` in this folder shows the format (ids and empty label columns, no text).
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
