# G4: answers with citations that can be checked (AMA-138, AMA-142; dev, 2026-12-19)

- Question: can every factual sentence of an answer carry a marker that maps to a section id of its context, can a
  deterministic validator check that, and what does one repair round change?
- What existed: the `vi` prompt already asks for a passage number after each idea, and `generate.read()` already
  counts the numbers that are not in the context. New in `data/pipeline/cite.py`: two stricter prompts, a
  sentence-level validator, one repair round, the citation grade and a per-sentence sheet. A marker `[n]` is the
  n-th section of the context, as `generate.context()` numbers them.
- Setup: 50 dev queries, context = top 5 of `k6-haiku-n20` (run in `../k6-llm-rerank/`), Claude Haiku 5.5, effort
  low, thinking off (the setting the G1 card proposes). qrels: `data/benchmark/retrieval/qrels/dev.qrels`.
  - (a) `vi` as it is: the cached G1 answers, validated only, no new call (`python -m pipeline.cite revalidate
    eval/cache/answers/k6-llm-rerank/k6-haiku-n20.claude-haiku-5-5.vi-k5-low-nothink.dev.jsonl`).
  - (b) `vi-cite-section`: no markers in the sentences, one last line `Nguồn: [1][3]`.
  - (c) `vi-cite`: every sentence and step ends with a marker; a safety reminder that is not from the passages
    goes on a line that starts with `Lưu ý an toàn:` and needs none.
  - (d) = (c) + validator + one repair round: when the validator finds an invalid marker or an uncited sentence,
    one more call gets the answer and the findings and returns a corrected answer; both versions are kept
    (`before` in the answers file).
- Commands: `pipeline generate --experiment k6-llm-rerank --system k6-haiku-n20 --model claude-haiku-5-5
  --thinking disabled --cite {section,sentence,repair}`. Result files: `*.gen.dev.json` here. Answers and
  sentence sheets: `eval/cache/answers/g4-citations/` (git-ignored).

## Measures (all automatic; none is answer quality)

- Invalid-citation rate: markers whose number is outside 1..k, over all markers.
- Sentence coverage: share of factual sentences with at least one valid marker. A sentence is a piece between
  sentence ends or line breaks that holds a word; a line ending with `:` (lead-in, heading) and the safety line
  are not counted. Abstentions (`[NO_ANSWER]`) are valid without citations and are left out.
- Citation grade: share of the cited sections (distinct per answer, abstentions left out) with qrels grade ≥ 1,
  and with grade 2. It says whether the citations point at relevant sections, not whether the sentences are
  faithful to them.
- Cost: tokens × the Haiku 5.5 rates (0.10 / 0.50 USD per million tokens in / out).

## Result (n = 50)

| Setting | Abstained | Invalid markers / markers | Sentence coverage (sentences) | Answers fully cited | Cited sections | Grade ≥ 1 | Grade 2 | Calls | Tokens in / out | Cost (USD) |
|---|---|---|---|---|---|---|---|---|---|---|
| (a) `vi` | 3 (018, 020, 031) | 0 / 200 | 0.538 (639) | 1 / 47 | 200 | 0.910 | 0.685 | 50 | 126,352 / 34,969 | 0.030 |
| (b) `vi-cite-section` | 4 (018, 024, 031, 041) | 0 / 175 | 0.096 (565) | 0 / 46 | 175 | 0.914 | 0.714 | 50 | 126,502 / 29,442 | 0.027 |
| (c) `vi-cite` | 5 (004, 015, 027, 033, 045) | 0 / 188 | 0.660 (450) | 6 / 45 | 188 | 0.878 | 0.675 | 50 | 132,502 / 32,120 | 0.029 |
| (d) `vi-cite` + repair | 10 (004, 014, 015, 018, 027, 031, 032, 033, 045, 047) | 0 / 170 | 0.843 (351) | 20 / 40 | 170 | 0.894 | 0.694 | 89 | 275,975 / 55,612 | 0.055 |

Abstentions against the context label (45 of 50 contexts hold a grade-2 section; `018`, `020`, `031` are all grade 0):

| Setting | Abstained with a grade-2 section in context | Answered with all sections grade 0 |
|---|---|---|
| (a) | 0 | 0 |
| (b) | 2 (`024`, `041`) | 1 (`020`) |
| (c) | 5 (`004`, `015`, `027`, `033`, `045`) | 3 (`018`, `020`, `031`) |
| (d) | 7 (`004`, `014`, `015`, `027`, `032`, `033`, `045`) | 1 (`020`) |

- (a) is the G1 run; its 200 cited sections are the 203 of the G1 card minus the 3 markers inside abstentions.
- Repair round of (d): triggered for 39 of 50 queries (39 of the 45 answers of (c); always for uncited sentences,
  never for an invalid marker). After it: 14 answers fully cited, 5 turned into abstentions (`014`, `018`, `031`,
  `032`, `047`), 20 still with uncited sentences. Uncited sentences in the 39 answers: 153 before, 55 after.
  The answers also got shorter: 450 counted sentences in (c), 351 in (d).

## Paired comparison over queries (bootstrap, 10,000 resamples, 95 % interval)

`python -m pipeline.cite paired <a.jsonl> <b.jsonl>`: per-answer values, over the queries that both settings
answered without `[NO_ANSWER]` (and, for the grades, cited at least one section), so the means are macro
averages and differ from the pooled shares of the table above.

| Comparison | Measure | n | First | Second | Difference | 95 % interval |
|---|---|---|---|---|---|---|
| (c) vs (a) | sentence coverage | 42 | 0.563 | 0.703 | +0.140 | +0.078 to +0.204 |
| (c) vs (a) | cited grade ≥ 1 | 41 | 0.902 | 0.919 | +0.017 | −0.009 to +0.047 |
| (c) vs (a) | cited grade 2 | 41 | 0.676 | 0.683 | +0.007 | −0.016 to +0.031 |
| (d) vs (c) | sentence coverage | 40 | 0.719 | 0.880 | +0.161 | +0.113 to +0.212 |
| (d) vs (c) | cited grade ≥ 1 | 40 | 0.892 | 0.892 | 0.000 | 0.000 to 0.000 |
| (d) vs (c) | cited grade 2 | 40 | 0.685 | 0.683 | −0.002 | −0.006 to 0.000 |

- Coverage is higher with the sentence-level prompt than with `vi`, and higher again after the repair round;
  both intervals exclude 0. No significant difference in citation grade in either comparison.
- The paired sets leave out the queries either setting marked `[NO_ANSWER]` (8 for c vs a, 10 for d vs c), and
  those are where the settings differ most.

## Reading (counts, not quality; n = 50, one run per setting)

- **No setting produced an invalid marker** (0 of 170 to 200 markers), so the validator's invalid-citation check
  and the repair round had nothing to fix on that side.
- **The citation prompts change which queries are refused.** Only (a) refuses exactly the three all-grade-0
  contexts. (c) refuses five contexts that hold a grade-2 section and answers the three all-grade-0 ones; (d)
  refuses seven with a grade-2 section. Whether those refusals and answers are acceptable is for the members.
- **Sentence coverage: 0.538 (a), 0.660 (c), 0.843 (d).** The repair round raises it by adding markers, by
  dropping sentences and by turning five answers into abstentions; it costs 39 more calls (0.055 USD against
  0.029 USD for the 50 queries).
- **Citation grade is about the same in all four settings** (grade ≥ 1: 0.88 to 0.91; grade 2: 0.68 to 0.71).
  The paired intervals above include 0.
- **An abstention under `vi-cite` is a marker, not a short refusal.** All 5 abstentions of (c) and all 10 of (d)
  start with `[NO_ANSWER]` and then go on with more than 400 characters of guidance that carries markers (in
  (b): 3 of 4 are that long, 1 carries markers; in (a) the 3 abstentions carry 3 markers in all). The validator
  counts such an answer as an abstention and does not check its sentences, and the sentence sheets leave them
  out, so the coverage of (c) and (d) is over the 45 and 40 answers without the marker only.
- No setting is proposed here: the abstention shift of (c) and (d) needs the members' sheets first.

## Faithfulness: pending the members' sheets

Whether each cited sentence says what its section says is a member judgment. Sheets, one line per cited sentence
(`query_id, query, sentence_no, sentence, cited_sections, faithful_0_1_2, annotator, note`):
`eval/cache/answers/g4-citations/k6-haiku-n20.claude-haiku-5-5.<setting>.dev.sheet.tsv`. Nothing is filled in yet.

## Limits

- n = 50, dev only, one model, one run per setting; intervals are given for the paired comparison only.
- Coverage depends on the sentence splitter (headings without `:`, sub-bullets and short fragments count as
  sentences), so compare settings with each other, not against 100 %. For (b) coverage is low by design: its
  markers are on the last line only.
- A valid marker on a relevant section does not make the sentence faithful.
- The repair round was only run on (c); its effect on answer content is not measured here.
