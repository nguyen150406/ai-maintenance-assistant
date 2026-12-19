# G4: answers with citations that can be checked (AMA-138, AMA-142; dev, 2026-12-19/20)

- Question: can every factual sentence of an answer carry a marker that maps to a section id of its context, can a
  deterministic validator check that, and what does one repair round change?
- What existed: the `vi` prompt already asks for a passage number after each idea, and `generate.read()` already
  counts the numbers that are not in the context. New in `data/pipeline/cite.py`: two stricter prompts, a
  sentence-level validator, one repair round, the citation grade and the members' sheets. A marker `[n]` is the
  n-th section of the context, as `generate.context()` numbers them.
- Setup: 50 dev queries, context = top 5 of `k6-haiku-n20` (run in `../k6-llm-rerank/`), Claude Haiku 5.5, effort
  low, thinking off (the setting the G1 card proposes). qrels: `data/benchmark/retrieval/qrels/dev.qrels`.
  - (a) `vi` as it is: the same requests as G1, so its answers come from the LLM cache (no new call); validated here.
  - (b) `vi-cite-section`: no markers in the sentences, one last line `Nguồn: [1][3]`.
  - (c) `vi-cite`: every sentence and step ends with a marker; a safety reminder that is not from the passages
    goes on a line that starts with `Lưu ý an toàn:` and needs none.
  - (c2) a second run of (c), live (no cache), to see what a rerun alone changes.
  - (d) = (c) + validator + one repair round: when the validator finds an invalid marker, an uncited sentence or
    `[NO_ANSWER]` with other text, one more call gets the answer and the findings and returns a corrected answer;
    both versions are kept (`before` in the answers file). Its first answers are those of (c) (same requests,
    from the cache), so (d) is not a run independent of (c).
  - (b), (c) and the repair ask the same abstention: "only one line `[NO_ANSWER]` and nothing else: no
    explanation, no guidance, no passage number". `vi` asks for `[NO_ANSWER]` on the first line and a short note
    after it.
- The four runs of (a) in `../g1-noise/` (on branch `feat/AMA-140-g2-context`; run 1 is G1's cached run, runs 2
  to 4 are live) give the spread of abstentions of one setting run again; every abstention difference below is
  read against it.

## Measures (all automatic; none is answer quality)

- Abstention: `[NO_ANSWER]` anywhere in the answer. Haiku often writes a reason first and the marker last, which
  `generate.read()` (marker at the start, the rule of G1 and g1-noise) does not count; both counts are given. An
  abstention is valid without citations when it is the marker alone; its other text is not checked.
- Invalid-citation rate: markers whose number is outside 1..k, over all markers.
- Sentence coverage: share of factual sentences with at least one valid marker, over the answers without
  `[NO_ANSWER]`. A sentence is a piece between sentence ends or line breaks with at least two words; titles, lines
  ending with `:`, the safety line and the `Nguồn:` line are not counted. Not given for (b), whose markers are on
  its last line by design.
- Citation grade: share of the cited sections (distinct per answer, abstentions left out) with qrels grade ≥ 1,
  and with grade 2. It says whether the citations point at relevant sections, not whether the sentences are
  faithful to them.
- Cost: tokens × the Haiku 5.5 rates (0.10 / 0.50 USD per million tokens in / out).

## Result (n = 50, one run per setting, two for `vi-cite`)

| Setting | Invalid markers / markers | Sentence coverage (sentences) | Answers fully cited | Answers without a citation | Cited sections | Grade ≥ 1 | Grade 2 | Calls | Tokens in / out | Cost (USD) |
|---|---|---|---|---|---|---|---|---|---|---|
| (a) `vi` | 0 / 192 | 0.598 (564) | 1 / 44 | 0 | 192 | 0.917 | 0.698 | 50 | 126,352 / 34,969 | 0.030 |
| (b) `vi-cite-section` | 0 / 133 | – | – / 40 | 3 | 133 | 0.962 | 0.752 | 50 | 127,102 / 20,941 | 0.023 |
| (c) `vi-cite` | 0 / 180 | 0.731 (417) | 2 / 45 | 0 | 180 | 0.900 | 0.700 | 50 | 133,102 / 28,964 | 0.028 |
| (c2) `vi-cite`, second run | 0 / 178 | 0.733 (400) | 9 / 46 | 1 | 178 | 0.933 | 0.708 | 50 | 133,102 / 28,067 | 0.027 |
| (d) `vi-cite` + repair | 0 / 180 | 0.889 (361) | 31 / 46 | 0 | 180 | 0.922 | 0.706 | 98 | 307,312 / 53,146 | 0.057 |

Repair round of (d): triggered for 48 of 50 queries (5 for `[NO_ANSWER]` with other text, 43 for uncited
sentences, 0 for an invalid marker). After it: 29 answers fully cited, 4 `[NO_ANSWER]` alone, 15 still not valid;
`[NO_ANSWER]` after and not before: 0. Uncited sentences in these answers: 112 before, 40 after.

### Abstentions

45 of 50 contexts hold a grade-2 section; `018`, `020`, `031` hold none (all grade 0), `047` grade 1 only.

| Setting | `[NO_ANSWER]` anywhere | … that differ from (a) | … at the start | … alone | … with a grade-2 section in context | Answered with all sections grade 0 |
|---|---|---|---|---|---|---|
| (a) `vi` | 6 (011, 018, 019, 020, 031, 047) | 0 | 3 (018, 020, 031) | 0 | 2 (011, 019) | 0 |
| (b) `vi-cite-section` | 10 (019, 020, 023, 026, 031, 032, 033, 040, 045, 047) | 8 (011, 018, 023, 026, 032, 033, 040, 045) | 2 (031, 047) | 2 (031, 047) | 7 (019, 023, 026, 032, 033, 040, 045) | 1 (018) |
| (c) `vi-cite` | 5 (027, 028, 031, 033, 047) | 7 (011, 018, 019, 020, 027, 028, 033) | 0 | 0 | 3 (027, 028, 033) | 2 (018, 020) |
| (c2) `vi-cite`, second run | 4 (018, 027, 028, 033) | 8 (011, 019, 020, 027, 028, 031, 033, 047) | 0 | 0 | 3 (027, 028, 033) | 2 (020, 031) |
| (d) `vi-cite` + repair | 4 (027, 031, 033, 047) | 6 (011, 018, 019, 020, 027, 033) | 4 (027, 031, 033, 047) | 4 (027, 031, 033, 047) | 2 (027, 033) | 2 (018, 020) |

| Comparison | `[NO_ANSWER]` anywhere: only in the first | … only in the second | `[NO_ANSWER]` at the start: only in the first | … only in the second |
|---|---|---|---|---|
| (b) vs (a) | 2 (011, 018) | 6 (023, 026, 032, 033, 040, 045) | 2 (018, 020) | 1 (047) |
| (c) vs (a) | 4 (011, 018, 019, 020) | 3 (027, 028, 033) | 3 (018, 020, 031) | 0 |
| (c2) vs (c) | 2 (031, 047) | 1 (018) | 0 | 0 |
| (d) vs (a) | 4 (011, 018, 019, 020) | 2 (027, 033) | 2 (018, 020) | 3 (027, 033, 047) |
| (d) vs (c) | 1 (028) | 0 | 0 | 4 (027, 031, 033, 047) |

Against the spread of (a): every query with `[NO_ANSWER]` in a run of (a) or in a setting here; the column per
setting marks `[NO_ANSWER]` anywhere.

| Query | Grades of the context | `vi` runs with `[NO_ANSWER]` anywhere (of 4) | … at the start | (a) | (b) | (c) | (c2) | (d) |
|---|---|---|---|---|---|---|---|---|
| 011 | 2 2 2 0 0 | 1 | 0 | x |  |  |  |  |
| 017 | 2 2 2 2 1 | 1 | 1 |  |  |  |  |  |
| 018 | 0 0 0 0 0 | 4 | 3 | x |  |  | x |  |
| 019 | 2 2 2 2 2 | 4 | 0 | x | x |  |  |  |
| 020 | 0 0 0 0 0 | 4 | 3 | x | x |  |  |  |
| 023 | 2 2 2 2 2 | 0 | 0 |  | x |  |  |  |
| 026 | 2 2 2 2 2 | 0 | 0 |  | x |  |  |  |
| 027 | 2 2 2 2 2 | 1 | 0 |  |  | x | x | x |
| 028 | 2 2 2 1 1 | 1 | 0 |  |  | x | x |  |
| 029 | 2 2 2 2 2 | 1 | 0 |  |  |  |  |  |
| 031 | 0 0 0 0 0 | 4 | 4 | x | x | x |  | x |
| 032 | 2 1 2 2 2 | 3 | 1 |  | x |  |  |  |
| 033 | 2 2 2 2 2 | 2 | 0 |  | x | x | x | x |
| 040 | 2 0 0 0 0 | 0 | 0 |  | x |  |  |  |
| 045 | 2 2 2 2 1 | 1 | 1 |  | x |  |  |  |
| 047 | 1 1 1 0 0 | 4 | 3 | x | x | x |  | x |

`[NO_ANSWER]` anywhere per run of (a): 6, 9, 7, 9; at the start: 3, 5, 3, 5. Decisions that differ between two
runs of (a) (all 6 pairs), anywhere: 3, 4, 4, 4, 5, 5; at the start: 2, 2, 2, 4, 4, 4.

## Paired comparison over queries (bootstrap, 10,000 resamples, 95 % interval)

Per-answer values over the queries that both settings answered without `[NO_ANSWER]` (and, for the grades,
cited at least one section), so the means are macro averages and differ from the pooled shares above. The
interval covers the sampling of queries only, not the variation between runs: (c2) vs (c) shows that part.

| Comparison | Measure | n | First | Second | Difference | 95 % interval |
|---|---|---|---|---|---|---|
| (b) vs (a) | cited grade ≥ 1 | 36 | 0.931 | 0.951 | +0.020 | -0.006 to +0.049 |
| (b) vs (a) | cited grade 2 | 36 | 0.665 | 0.745 | +0.081 | +0.030 to +0.138 |
| (c) vs (a) | sentence coverage | 41 | 0.627 | 0.746 | +0.119 | +0.068 to +0.174 |
| (c) vs (a) | cited grade ≥ 1 | 41 | 0.911 | 0.930 | +0.019 | +0.000 to +0.042 |
| (c) vs (a) | cited grade 2 | 41 | 0.682 | 0.715 | +0.033 | +0.010 to +0.059 |
| (c2) vs (c) | sentence coverage | 44 | 0.753 | 0.781 | +0.028 | -0.022 to +0.076 |
| (c2) vs (c) | cited grade ≥ 1 | 44 | 0.912 | 0.929 | +0.017 | -0.008 to +0.045 |
| (c2) vs (c) | cited grade 2 | 44 | 0.712 | 0.721 | +0.009 | -0.024 to +0.043 |
| (d) vs (a) | sentence coverage | 42 | 0.627 | 0.916 | +0.288 | +0.242 to +0.337 |
| (d) vs (a) | cited grade ≥ 1 | 42 | 0.913 | 0.944 | +0.030 | +0.006 to +0.059 |
| (d) vs (a) | cited grade 2 | 42 | 0.681 | 0.722 | +0.042 | +0.013 to +0.074 |
| (d) vs (c) | sentence coverage | 45 | 0.747 | 0.911 | +0.164 | +0.132 to +0.194 |
| (d) vs (c) | cited grade ≥ 1 | 45 | 0.892 | 0.903 | +0.011 | +0.000 to +0.030 |
| (d) vs (c) | cited grade 2 | 45 | 0.696 | 0.705 | +0.009 | -0.011 to +0.033 |

## Reading (counts, not quality)

- **No setting produced an invalid marker** (0 of 133 to 192 markers), so the invalid-citation check and the
  repair round had nothing to fix on that side.
- **Sentence coverage: 0.598 (a), 0.731 and 0.733 (c, c2), 0.889 (d).** The sentence-level prompt raises it
  (+0.119, interval +0.068 to +0.174) and the repair round raises it again (+0.164 over (c)); both well above the
  +0.028 that the second run of (c) moved on its own. The repair adds markers and drops sentences (417 counted
  sentences in (c), 361 in (d)); it costs 48 more calls (0.057 USD against 0.028 USD for the 50 queries).
- **Citation grade: the differences are small and of the size a rerun gives.** The intervals of (c) vs (a) and
  (d) vs (a) exclude 0 (+0.01 to +0.04), but the second run of (c) alone moved grade ≥ 1 by +0.017 and grade 2 by
  +0.009, and the intervals do not include that variation. (b) vs (a) on grade 2 (+0.081, +0.030 to +0.138) is
  the only difference clearly larger than the rerun, from one run of (b), over 36 queries.
- **The "marker alone" rule is not followed.** Of the `[NO_ANSWER]` answers, 2 of 10 in (b), 0 of 5 in (c) and 0
  of 4 in (c2) are the marker alone; the others give a short reason and put the marker on the last line. By the
  marker at the start (`generate.read()`, the rule G1 reports), (c) and (c2) abstain on no query. Only the repair
  round turns them into the marker alone (4 of 5; the fifth, `028`, became an answer). Under `vi` the marker also
  sits after a reason or inside guidance in 3 of 6 answers of (a) (`011`, `019`, `047`). Which rule the app
  should read is a team decision.
- **Abstentions against the spread of (a).** Two runs of the identical `vi` setting differ on 3 to 5 decisions by
  the marker anywhere (2 to 4 at the start), and (c) and (c2) differ on 3. So:
  - (c), (c2), (d): 4 or 5 abstentions, at or below the 6 to 9 of the runs of (a). They differ from (a) on 6 to 8
    decisions, more than two runs of (a) do. Half of those queries also move between runs of (a) (`011`, `027`,
    `028`, `033`); `018`, `031` and `047` (marked in 4 of 4 runs of (a)) are marked in 1 of the 2 runs of
    `vi-cite`. The two that differ in every run so far are `019` (grade-2 context, `[NO_ANSWER]` in 4 of 4 runs of
    (a), never at the start) and `020` (all grade 0, 4 of 4): no run of `vi-cite` marks them (0 of 2). `027` and
    `033` are marked in 2 of 2 runs of `vi-cite` and in 1 and 2 of 4 runs of (a), `028` in 2 of 2 against 1 of 4:
    suggestive, not established with 2 runs.
  - (b): 10 abstentions, above the 6 to 9 of (a), 7 of them with a grade-2 section in context; 3 (`023`, `026`,
    `040`) are marked in no run of (a). One run: this needs repeats before it is read as an effect.
  - Whether the refusals and answers on these queries are acceptable is for the members.
- No setting is proposed here: the abstention reading rule and the members' sheets come first.

## Faithfulness: pending the members' sheets

Whether each cited sentence says what its section says is a member judgment. Sheets
(`query_id, query, sentence_no, sentence, cited_sections, faithful_0_1_2, annotator, note`):
`eval/cache/answers/g4-citations/k6-haiku-n20.claude-haiku-5-5.<setting>.dev.sheet.tsv`, one line per cited
sentence, and for (b) one line per answer (`sentence_no` = `all`) with all its cited sections. Nothing is filled
in yet.

## Limits

- n = 50, dev only, one model. One run of (a) here (four in g1-noise), (b) and (d); two of (c). The bootstrap
  intervals cover the queries, not the runs.
- Coverage depends on the sentence splitter (headings without `:`, sub-bullets and short fragments count as
  sentences), so compare settings with each other, not against 100 %.
- A valid marker on a relevant section does not make the sentence faithful.
- The repair round was only run on (c); its effect on answer content is not measured here.
- The (a) runs 2 to 4 come from the g1-noise experiment (branch `feat/AMA-140-g2-context`); their answers are in
  the shared cache `eval/cache/answers/g1-noise/live-{1,2,3}/`, which `tables` reads.

## Reproduction

From `data/` (the answers and sheets go to `eval/cache/answers/g4-citations/`, git-ignored; the result files
`*.gen.dev.json` here). A cached run makes no call; `--live` makes 50 and overwrites (c2).

```bash
for m in baseline section sentence repair; do
  uv run --extra llm python -m pipeline generate --experiment k6-llm-rerank --system k6-haiku-n20 \
    --model claude-haiku-5-5 --thinking disabled --cite $m
done
# (c2), one live run of (c): uncached, so not replayable
uv run --extra llm python -m pipeline generate --experiment k6-llm-rerank --system k6-haiku-n20 \
  --model claude-haiku-5-5 --thinking disabled --cite sentence --live
uv run python -m pipeline.cite tables                      # every table and count above
uv run python -m pipeline.cite paired <a.jsonl> <b.jsonl>  # one comparison, as JSON
```
