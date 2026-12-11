# q3-crosslingual (Q3, cross-lingual retrieval; RQ2)

Shared folder: M2's language-aware fusion (this card, `q3-langfusion*`) and M3's query translation by LLM go into one table, so that Holm covers every Q3 candidate. M3 adds their candidates to this card before running them.

- Question: when a Vietnamese query meets English sections (iFixit), or an English query meets Vietnamese ones, BM25 can match only words that look the same in both languages. Does it help to let BM25 vote on those sections with only the tokens that cross languages, and leave the meaning to the dense model?
- Baseline: `current-best` = `hybrid-e5-small` (BM25 `syllable+fold` + `multilingual-e5-small`, RRF k = 60, depth 100).
- Candidates (M2, 2):
  - `q3-langfusion-drop`: BM25 scores only the chunks in the query's language. Chunks in the other language get no BM25 vote; dense still ranks them.
  - `q3-langfusion-tokens`: chunks in the query's language get the usual BM25 score. Chunks in the other language are scored by BM25 on the query's crossing tokens only: tokens with a digit, and codes, model codes and brand names found by `pipeline/detect.py`. With no crossing token they get no BM25 vote, as in `drop`.
- Query language: the query's `language` field (vi or en), as an oracle language ID. Production takes it from query understanding (`Understanding.language`). Chunk language: the chunk's `language` field from the index (998 vi, 351 en; every en chunk is iFixit).
- Fixed: index `kb-2026-12-10-53593f`, dev split, depth 100, no filter, qrels with the R1/R2 pool extension.
- Data: (1) `dev` (42 vi, 8 en), to check same-language queries; (2) the `xl` variant (the same 50 queries translated vi ↔ en), the cross-language test. `xl` is still `status: draft` (LLM-drafted, waiting for a member's review): its numbers are provisional until the review, and are rerun if a query is reworded.
- Primary metric: nDCG@10 on `xl`. Secondary: nDCG@10 on `dev` (no loss allowed), recall@10 on relevant iFixit (en) sections, MRR@10, judged@10.
- Expected effect and why: positive on `xl` and on vi queries whose relevant sections are iFixit. BM25 on another language matches function words and noise ("the", "on", brand names inside unrelated pages); dropping those votes lets dense rank the other-language sections. `tokens` keeps the exact codes and model numbers, which cross languages unchanged. On same-language queries nothing changes for same-language sections, but other-language sections lose BM25 votes, which can help or hurt a little.
- Decision rule: a candidate replaces the baseline if, on `xl`, Holm p < 0.05 and the 95% CI excludes 0, and on `dev` its nDCG@10 CI does not lie below 0. Holm runs over every Q3 candidate (M2's and M3's). If both of mine pass, the higher mean; within the MDE of each other, `drop` (simpler). Otherwise `current-best` stays. judged@10 ≥ 0.9 before trusting a score; below that, the run goes to M1 for pooling first.
- Cost: 3 runs × 2 query sets with cached passage vectors; no download, no LLM call.
- Result (after the run): below.
