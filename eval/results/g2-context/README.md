# G2: how the context of the answer is built (AMA-140, AMA-141)

**Question.** Does the answer change, and does the prompt get cheaper, when the context holds the matched chunk(s) of
each section instead of the whole section (AMA-140), or the same sections in document order (AMA-141)?

**Status (2026-12-19): the four variants and one noise rerun of the baseline are run; the numbers below were
recomputed from the answer files. Which variant answers better is pending the members' sheets.**

## Setup

- Dev, 50 queries. Run of `k6-haiku-n20` (current-best), top 5 sections. Claude Haiku 5.5, prompt `vi`, effort low,
  thinking off: the baseline setting proposed in `../g1-answers/README.md`. The baseline row is a cache replay of
  `../k6-llm-rerank/k6-haiku-n20.claude-haiku-5-5.vi-k5-low-nothink.gen.dev.json` (same counts, 0 new calls).
- `pipeline generate --context full|chunks|chunks+neighbours --order best|document` (`data/pipeline/passages.py`).
  - `chunks`: the matched chunk of each section. `chunks+neighbours`: that chunk and the one before and after it in
    the same section (fewer at a section edge).
  - **Which chunk matched is recomputed.** Run files keep section ids and one score per section, not the chunk. The
    matched chunk is the best BM25 chunk of the section for the query (the index's analyzer). It is not necessarily
    the chunk that the dense or the rerank stage scored.
  - `document`: grouped by source document (documents in the order of their best section), then by position.
  - A full section is cut at 2000 characters, as in G1. The chunk modes are not cut: the window bounds them.
- Index `kb-2026-12-10-53593f`: 1,349 chunks in 1,070 sections; 971 sections are a single chunk.

## Result (n = 50, one run per setting, variants replayed from the cache where the context is unchanged)

| Context | Order | Prompt tokens mean | p95 | Input vs baseline | Abstains on | Contexts that differ | Answers that differ | Jaccard of those, mean (min) | Answer chars mean |
|---|---|---|---|---|---|---|---|---|---|
| full (baseline) | best | 2,527 | 4,042 | – | 018, 020, 031 | – | – | – | 1,166 |
| chunks | best | 2,237 | 3,103 | −11.5% | 018, 031 | 17 | 17 | 0.43 (0.28) | 1,178 |
| chunks+neighbours | best | 2,498 | 3,967 | −1.1% | 018, 020, 031 | 10 | 10 | 0.42 (0.12) | 1,179 |
| full | document | 2,527 | 4,042 | 0% | 018, 028, 031, 032, 047 | 34 | 34 | 0.49 (0.28) | 1,194 |
| chunks+neighbours | document | 2,498 | 3,967 | −1.1% | 018, 020, 028, 031, 032, 047 | 38 | 38 | 0.48 (0.12) | 1,193 |
| **noise: full, rerun with the cache off** | best | 2,527 | 4,042 | 0% | 017, 018, 031, 045, 047 | 0 | 50 | 0.50 (0.04) | 1,164 |

- **Noise row** (`../g2-context-noise/`, `--live`, the same 50 prompts as the baseline): all 50 answers differ from
  the baseline, with the same word overlap as the variants (0.50), and four abstention decisions change (new: 017
  and 045, both with grade-2 sections, and 047; dropped: 020). The variants change at most four. So the answer
  changes and the abstention flips of the variants are within what a rerun of the identical prompt gives.

- Input cost follows the prompt tokens (sum 126,352 → 111,854 / 124,901 / 126,352 / 124,901). Output tokens are in the
  `*.gen.dev.json` files.
- Jaccard = word-set overlap with the baseline answer, lower-cased, split on white space. An answer changes only
  when its context changes (the cache replays the rest), and every changed context gave a different answer: the
  sets of query ids are equal for all four variants (checked).
- Only 27 of the 250 context slots are sections with more than one chunk, and 16 are longer than 2000 characters.
  That is why `chunks+neighbours` changes 10 contexts and saves 1.1% of the input.
- The 2000-character cut of the baseline: in 3 of those 16 slots the matched chunk starts after the cut, so the
  baseline shows none of it (018, 022, 041; sections of grade 0, 1, 0). In 2 more it starts just before the cut
  (characters 1,931 and 1,984; grade-2 sections of 017 and 024), so the baseline shows its first 69 and 16
  characters. The chunk modes show these chunks whole.
- Grade-2 text in the context: 45 of 50 queries have a grade-2 section in the top 5 in every variant (same
  sections). The matched (BM25) chunk of a section is always kept. Grade-2 sections that lost other chunks: 16 with
  `chunks`, 7 with `chunks+neighbours` (either order). Whether the dropped chunks held the answer is not measured.
- Abstention changes against the baseline:
  - `chunks`: answers 020 (all five sections grade 0; the baseline abstains).
  - `chunks+neighbours`: none.
  - `document`: answers 020; abstains on 028 and 032 (grade-2 sections in the context) and on 047 (grades 1, 1, 1, 0, 0).
  - `chunks+neighbours` in document order: abstains on 028, 032 and 047 as well, and still on 020. This is not a
    second observation for 028, 032 and 047: they are not among the 10 queries whose `chunks+neighbours` context
    differs from the full one, so the context equals that of `document` and the cache replayed the same answers.

## Conclusion

- Automatic, on cost: `chunks` uses 11.5% fewer input tokens and `chunks+neighbours` 1.1% fewer; document order
  costs the same. This is the only difference that the run supports.
- Abstentions: no difference from the baseline can be claimed. `chunks+neighbours` has the same three, the other
  variants differ by one to four decisions, and a rerun of the baseline itself differs by four (noise row).
- Document order costs the same input and changes four abstention decisions (three new: 028, 032, 047; one
  dropped: 020). Two of the new ones have a grade-2 section in the context.
- Both together: 1.1% fewer input tokens and six abstentions (the baseline's three and 028, 032, 047).
- Which answers are better: **pending the members' sheets**
  (`eval/cache/answers/g2-context/*.sheet.tsv`, one per setting, the G1 sheet format).

## Limits

- One run per setting and one noise rerun. The model is not deterministic at this setting: an abstention flip
  or a changed answer on one run is not evidence of an effect of the context.
- n = 50, dev only. No bootstrap CI: the per-query differences are in 10 to 38 queries.
- The matched chunk is a BM25 recomputation (see Setup).
- The chunk modes are not cut at 2000 characters, so they differ from the baseline in two ways at once for the 16
  long slots: less of the section, and a part of it that the baseline cut off.
