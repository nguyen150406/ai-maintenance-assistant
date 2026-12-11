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

## Result (M2 candidates; dev, 50 queries, harness commit c3287c4, not dirty)

| Query set | System | nDCG@10 | Δ | 95% CI | p (Holm) | W/T/L | MDE | judged@10 |
|---|---|---|---|---|---|---|---|---|
| `xl` | `hybrid-e5-small` | 0.316 | | | | | | 0.686 |
| `xl` | `q3-langfusion-drop` | 0.216 | **−0.099** | [−0.163, −0.048] | 0.0004 | 0/35/15 | 0.082 | 0.580 |
| `xl` | `q3-langfusion-tokens` | 0.247 | **−0.068** | [−0.126, −0.023] | 0.0065 | 1/37/12 | 0.074 | 0.612 |
| `dev` | `hybrid-e5-small` | 0.445 | | | | | | 1.000 |
| `dev` | `q3-langfusion-drop` | 0.444 | −0.002 | [−0.014, +0.009] | 1.00 | 1/48/1 | 0.016 | 1.000 |
| `dev` | `q3-langfusion-tokens` | 0.444 | −0.002 | [−0.014, +0.009] | 1.00 | 1/48/1 | 0.016 | 1.000 |

Holm here covers M2's two candidates only; M3's candidates join the same table when they run. On `dev` both candidates rank identically. The relevant iFixit (en) sections in the top 10 are 16 for all three systems, so that secondary metric does not move.

**judged@10 on `xl` is below 0.9** for all three runs, including the baseline. Only the bge-m3 hybrid was pooled on `xl`. Under the rule, the `xl` runs go to M1 for pooling before the scores are final. The direction is unlikely to change, for two reasons:
- From the baseline to `drop`, the top-10 lists lose 38 Vietnamese sections already judged relevant (68 → 30 over the 50 queries), and gain 55 unjudged English sections.
- Even if a third of those English sections turned out relevant, the loss would remain.

**Decision.** Both candidates are significantly worse on `xl` and no different on `dev`. **`current-best` stays `hybrid-e5-small`.** The `xl` numbers stay provisional until two things happen: M1 pools these runs, and a member reviews the `xl` drafts.

**Why the idea fails here: the premise "other-language BM25 matches are noise" is false for this KB.**
- **Repair cards mix languages.** Their chunks are labelled `vi`, but 30 of 187 contain at least five common English words. On `xl`, English queries reach the relevant cards through BM25 on that English text, for example:
  - `q-dev-044` ("LG aircon indoor unit keeps dripping water down the wall") matches card `water-leaking-indoor` on "indoor", "unit", "wall", "water";
  - `q-dev-004` (Daikin U4) matches the `daikin-u4` card sections on "code", "unit".
  - `drop` removes those votes, and both queries fall to 0 (0.43 → 0 and 0.87 → 0).
- **Vietnamese articles keep English and Japanese terms.** Mode names stay as written: `q-dev-046` ("… after I switched on econo") reaches the Daikin remote manual through "econo". It falls from 0.92 to 0 under both modes, because "econo" is not a crossing token: it has no digit and is not a code or a brand.
- **Codes survive in `tokens` mode.** `q-dev-015` ("WW80J4233 keeps showing SUD", 0.39) and `q-dev-003` (0.40) keep their scores with `tokens` and lose them with `drop`. That is why `tokens` loses less.

**Not tested here (after seeing the numbers, so not a candidate of this card):** marking the repair cards as bilingual, and keeping BM25 on every word for them. The `xl` drafts need review first, and the pool needs these runs. Query translation (M3) attacks the same gap from the query side.
