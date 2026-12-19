# g0-judge (G0: preparing the validation of an LLM judge for RAG answers; AMA-150, candidates AMA-154 and AMA-155)

**Status: everything up to the members' labels is ready; no judge is validated and there is no result yet.**
The labels in `judge.claude-haiku-5-5.json` come from a judge that is not validated: they are material for the
kappa, not findings about the answers.

- Question: does an LLM judge agree with the members well enough to label answers in their place?
- Rule (evaluation plan, section 8): an LLM judge is allowed only after Cohen's kappa ≥ 0.6 against human labels on
  at least 50 answers. Here that is checked per dimension.
- Candidates: `claude-haiku-5-5` (AMA-154) and `claude-sonnet-5-5` (AMA-155). The Groq candidates were dropped when
  the project moved to Claude.
- What is judged: four labels per answer, defined in `docs/05-evaluation/answer-judging-guideline.md`:
  `faithfulness`, `relevance`, `abstention`, `safety`. The judge prompt (`JUDGE` in `data/pipeline/judgeset.py`) is
  that guideline in short form.

## What exists

| Piece | Where |
|---|---|
| Guideline for members and judge | `docs/05-evaluation/answer-judging-guideline.md` |
| Code: `sample`, `sheets`, `judge`, `kappa`, `spend` | `data/pipeline/judgeset.py`, tests in `data/pipeline/tests/test_judgeset.py` |
| Judge-set: 60 items (id, source, strata, a hash of what is shown), seed 0 | `manifest.json` |
| Sheet format: ids and empty label columns, no text | `sheet.template.tsv` |
| Blind sheets with the text, one per member, each in its own order | `eval/cache/g0-judge/sheet.M1.tsv`, `.M2.tsv`, `.M3.tsv` (git-ignored: they repeat KB text) |
| Labels of the Haiku judge | `judge.claude-haiku-5-5.json` |

## The judge-set (dev split, n = 60)

Pool: the 700 answers of the 14 answer runs listed as `SOURCES` in `judgeset.py`. These are the runs of
`g1-answers` and `k6-llm-rerank` that exist at commit 51d7394 and were written from a context: all by
`claude-haiku-5-5` at effort low on index `kb-2026-12-10-53593f`, prompts `vi`, `en` and `vi-partial`, 3, 5 or 8
passages, thinking on or off. Left out: the `judge-*` runs (they answer another question, whether the context is
sufficient) and `vi-k0` (no context to be faithful to).

Sampling: round-robin over the cells of the four strata, each cell shuffled with seed 0, at most one answer per
(query, answer text). Thinking is read from the committed record of each run.

| Stratum | Pool (700 answers, 50 queries) | Judge-set (60 answers, 27 queries) |
|---|---|---|
| answer starts with `[NO_ANSWER]` | 109 yes, 591 no | 27 yes, 33 no |
| a grade-2 passage in the context | 606 yes, 94 no | 31 yes, 29 no |
| query language | 406 Vietnamese, 182 unaccented, 112 English | 22 Vietnamese, 16 unaccented, 22 English |
| thinking of the generator | 500 on, 200 off | 36 on, 24 off |

- The round-robin takes from every cell in turn, so rare cells are over-represented on purpose: each label needs
  enough items for a kappa. **No rate measured on this set describes a system.**
- 24 of the 27 refusals cite a passage after the marker, and 1 answer carries the marker away from the first line.
  The guideline says how to label both (the refusal under `abstention`, what follows under the other three).
- "A grade-2 passage" and the `context_grades` column come from the grades stored with each answer. For all 3,524
  passages of the pool they equal the committed dev qrels (sha256 `d92a3874`), which Claude labelled.
- `item_id` is a hash of the source. The sheets carry no system, model or setting name.

## The judges

Each item is one call: the guideline prompt, then question, passage grades, passages and answer. The reply is one
JSON object asked for in the prompt and checked against the closed label sets. A reply that does not parse or uses
another label gets no label and is listed under `invalid`.

| Candidate | Run | Labelled | Tokens in / out, one pass | Cost of one pass |
|---|---|---|---|---|
| `claude-haiku-5-5`, effort low | yes | 60 of 60, 0 invalid | 206,602 / 24,686 | 0.033 USD |
| `claude-sonnet-5-5`, effort low | **not run** | – | – | 0.66 USD estimated |

- **Sonnet is not run: it is a budget decision for the user.** The estimate assumes that Sonnet counts tokens like
  Haiku (2.08 characters per prompt token) and writes as much (411 completion tokens per item, thinking included).
  The command is ready:
  - estimate only, no call: `python -m pipeline.judgeset judge --model claude-sonnet-5-5 --max-usd 0`
  - two items, printed and not saved, 0.023 USD estimated: `... judge --model claude-sonnet-5-5 --max-usd 0.70 --limit 2`
  - the run: `... judge --model claude-sonnet-5-5 --max-usd 0.70`, then
    `... kappa ../eval/results/g0-judge/judge.claude-haiku-5-5.json ../eval/results/g0-judge/judge.claude-sonnet-5-5.json`
- **Judge–judge agreement (Haiku vs Sonnet): not available**, since Sonnet is not run. When it exists it is still
  not a validation: two models agreeing says nothing about agreeing with people.
- Parsing: in an earlier pass two Haiku replies held two JSON objects, the first, then "Wait, the answer should be
  only one JSON object. Corrected reply:" and a second one with another `abstention` label. `parse` reads the last
  object of a reply. Both items are refusals that cite passages after the marker, on a context where every passage
  has grade 0.
- Spend so far on judge calls: 158 calls to `claude-haiku-5-5`, 538,694 tokens in and 63,273 out, 0.0855 USD
  (`spend`). That is more than one pass because it holds a pass with an earlier wording of the prompt and a pass
  on a wrong sample (see History).

## Result

None yet. The member–judge and member–member kappa are **pending the members' sheets**.

## Steps for the members

All commands run from `data/` with the project's Python.

1. Read `docs/05-evaluation/answer-judging-guideline.md` and settle the open labels of its four examples together.
   Do not open `manifest.json` or `judge.*.json` in this folder before your sheet is filled.
2. Take your own sheet, `eval/cache/g0-judge/sheet.M1.tsv`, `.M2.tsv` or `.M3.tsv`. The sheets are not in git. On
   a machine that has index `kb-2026-12-10-53593f` and the 14 answer files in `eval/cache/answers`,
   `python -m pipeline.judgeset sheets` writes them again; it stops if an answer, its context or its grades are no
   longer the ones of the manifest, and it never overwrites a sheet that holds a label. Otherwise ask a member who
   has them for your file.
3. Open it in a spreadsheet as tab-separated UTF-8. Fill `faithfulness`, `relevance`, `abstention`, `safety` on
   every row with the labels of the guideline, and `note` where you hesitated. Do not add, remove or reorder
   columns. Do not talk about an item with the others until all three sheets are filled.
4. Save as tab-separated UTF-8 under the same name. To keep the labels in the repository without the text:
   `cut -f1,6-11 ../eval/cache/g0-judge/sheet.M1.tsv > ../eval/results/g0-judge/labels.M1.tsv` (the columns of
   `sheet.template.tsv`), and commit that file.
5. Agreement, for any number of sheets, label files and judge files, every pair, per dimension:
   `python -m pipeline.judgeset kappa ../eval/results/g0-judge/labels.M1.tsv ../eval/results/g0-judge/labels.M2.tsv ../eval/results/g0-judge/judge.claude-haiku-5-5.json`
   It prints n, kappa and a 95% CI, and first lists every label that is not spelled as in the guideline (such a
   label is left out of its dimension, like a blank one).
6. Decide per dimension. Member vs judge: kappa ≥ 0.6 with n ≥ 50 → the judge may be used for that dimension.
   Otherwise amend the guideline or the prompt, run the judge again and validate on items that were not used to
   amend them. Member vs member below 0.6 means the guideline is not clear enough yet, whatever the judge does.

## Commands behind the numbers

| Numbers | Command (from `data/`) |
|---|---|
| Pool and judge-set strata, queries, refusal counts, stored grades vs qrels; checks that the 14 sources and seed 0 still give `manifest.json` | `python -m pipeline.judgeset sample` |
| Haiku: labelled, invalid, tokens, cost of one pass, characters per token (from the cache, no call) | `python -m pipeline.judgeset judge --model claude-haiku-5-5 --max-usd 0.05` |
| Sonnet estimate | `python -m pipeline.judgeset judge --model claude-sonnet-5-5 --max-usd 0` |
| Calls made and their cost | `python -m pipeline.judgeset spend` |
| qrels hash | `shasum -a 256 benchmark/retrieval/qrels/dev.qrels` |

## Limits

- The set is 60 answers on 27 of the 50 dev queries, all written by one model (Haiku 5.5). Answers on the same
  query are not independent, so the CI of the kappa resamples queries, not answers.
- Kappa is unweighted, also for the ordered `supported / partly / unsupported`. A dimension where nearly every
  item has the same label (possibly `safety`, where many items may be `na`) can have a low kappa at high raw
  agreement and a wide CI: read n and the CI, not only the value.
- The Haiku judge labels answers that Haiku wrote, against grades that Claude gave. Only the agreement with the
  members counts as evidence; agreement between models does not.
- "Context sufficient" is taken from the dev qrels, not re-judged, so the `abstention` label inherits their errors.
- Haiku 5.5 takes no temperature. The committed labels are the cached pass; a pass made without the cache can give
  other labels.
- The cost guard counts characters and uses the two constants measured on the Haiku pass. For Haiku it gives
  0.033 USD, as measured; for another model it is an estimate.
- Not verified: opening and saving the sheets in a spreadsheet program.

## History

- 2026-12-19: a second `sample` run changed the set (commit ec6b72b), because the pool was every answer file found
  in the shared cache and another branch had added one. Since a4e9cf9 the pool is the fixed list of 14 runs and the
  set is again the 60 items of the first sample (0ead9eb).
