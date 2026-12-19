# G4: answers with citations that can be checked (AMA-138, AMA-142; dev, 2026-12-19)

- Question: can every factual sentence of an answer carry a marker that maps to a section id of its context, can a
  deterministic validator check that, and what does one repair round change?
- What existed: the `vi` prompt already asks for a passage number after each idea, and `generate.read()` already
  counts the numbers that are not in the context. New in `data/pipeline/cite.py`: two stricter prompts, a
  sentence-level validator, one repair round, the citation grade and a per-sentence sheet. A marker `[n]` is the
  n-th section of the context, as `generate.context()` numbers them.
- Setup: 50 dev queries, context = top 5 of `k6-haiku-n20` (run in `../k6-llm-rerank/`), Claude Haiku 5.5, effort
  low, thinking off (the setting the G1 card proposes). qrels: `data/benchmark/retrieval/qrels/dev.qrels`.
  - (a) `vi` as it is: the cached G1 answers, validated only, no new call.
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
- Cost: tokens × the Haiku 5.5 rates the earlier cards use (0.10 / 0.50 USD per million tokens in / out); the
  rates were taken from those cards, not checked again.

## Result (n = 50)

RESULT_TABLE

## Faithfulness: pending the members' sheets

Whether each cited sentence says what its section says is a member judgment. Sheets, one line per cited sentence
(`query_id, query, sentence_no, sentence, cited_sections, faithful_0_1_2, annotator, note`):
`eval/cache/answers/g4-citations/k6-haiku-n20.claude-haiku-5-5.<setting>.dev.sheet.tsv`. Nothing is filled in yet.

## Limits

- n = 50, dev only, one model, one run per setting; no confidence interval is given for these counts.
- Coverage depends on the sentence splitter (headings without `:`, sub-bullets and short fragments count as
  sentences), so compare settings with each other, not against 100 %. For (b) coverage is low by design: its
  markers are on the last line only.
- A valid marker on a relevant section does not make the sentence faithful.
- The repair round was only run on (c); its effect on answer content is not measured here.
