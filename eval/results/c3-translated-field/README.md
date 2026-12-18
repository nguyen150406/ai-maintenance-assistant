# c3-translated-field (C3, a translated field for BM25; RQ1)

- Question: BM25 cannot match a Vietnamese query to an English chunk. Does adding a Vietnamese machine translation of the 351 English chunks to the text BM25 indexes bring the English iFixit sections to Vietnamese queries?
- Baseline: `hybrid-e5-small` (`current-best`). Through the reranker: `hybrid-e5-small-k2-n50-l256`.
- Candidates (one each, no multiple-comparison correction needed within a table):
  - `c3-e5-tr`: BM25 indexes each English chunk as its text plus its Vietnamese translation. The dense side, the stored chunks and what the reranker reads are unchanged.
  - `c3-e5-tr-rr50`: the same first stage read by the reference reranker (bge-reranker-v2-m3, top 50, length 256).
- Translator: `VietAI/envit5-translation` (OpenRAIL licence, T5-base size), greedy decoding, line by line, offline at index time; cached in `eval/cache/seq2seq`. It adds nothing to query latency.
- Only English → Vietnamese. A smoke test before this card (no qrels involved) found the same model's Vietnamese → English output degenerate (repeated phrases) with greedy decoding, so Vietnamese chunks are not translated. The curated repair cards already carry an English summary line.
- Fixed: index `kb-2026-12-10-53593f`, dev split, no filter. Also run on the `xl` variant (descriptive).
- Primary metric: nDCG@10. Secondary: `xl_recall@50` and `xl_recall@10` on the Vietnamese queries (90 of their 631 relevant pairs are English sections), recall@50, judged@10, and nDCG@10 of the 8 English queries (their chunks get longer, which changes BM25 length normalization).
- Pooling: as in L1, the top 10 of every run is pooled and labelled before the numbers are read.
- Expected effect and why: `xl_recall@50` rises for Vietnamese queries, because repair vocabulary translates literally ("drain pump" → "bơm xả"). nDCG@10 moves little without a reranker: most Vietnamese queries already have a Vietnamese grade-2 section, and only 4 dev queries (all English) depend on a cross-language section. Risk: wrong translations of part names add noise terms.
- Decision rule: Holm p < 0.05 (one candidate: the plain p), CI excludes 0, within the budget; else `current-best` stays. A new field changes the index, so adoption would also need a KB version built with it.
- Cost: no download left (the model is in the local cache); one translation pass over 351 chunks, a few minutes on MPS; no LLM call.
- Result (after the run): below.

## Result (dev, 50 queries, harness commit 9ab20cd, not dirty, qrels c193d09b)

judged@10 = 1.000 for every run, on dev and on `xl`. The translation runs at index time, so query latency is the baseline's; it was not measured again.

| System | nDCG@10 | Δ | 95% CI | p | W/T/L | MDE | `xl_recall@10` | `xl_recall@50` | recall@50 |
|---|---|---|---|---|---|---|---|---|---|
| `hybrid-e5-small` | 0.438 | | | | | | 0.013 | 0.071 | 0.636 |
| `c3-e5-tr` | 0.428 | -0.009 | [-0.028, +0.008] | 0.316 | 14/17/19 | 0.026 | 0.018 | 0.143 | 0.662 |
| `hybrid-e5-small-k2-n50-l256` | 0.590 | | | | | | 0.041 | | |
| `c3-e5-tr-rr50` | 0.624 | +0.034 | [+0.003, +0.075] | 0.060 | 12/33/5 | 0.054 | 0.083 | | |

Secondary metrics, `c3-e5-tr` against the baseline (`xl_recall` is over the 32 queries that have a relevant section in another language, with the qrels of this round):
- `xl_recall@50` +0.072, CI [+0.023, +0.128], p 0.011;
- `xl_recall@10` +0.004, CI [+0.000, +0.013] (not significant);
- recall@50 +0.026, CI [-0.002, +0.057], p 0.098.
Through the reranker, `xl_recall@10` +0.042, CI [+0.006, +0.087], p 0.060.

Δ nDCG@10 by language (descriptive):

| Language | n | `c3-e5-tr` | `c3-e5-tr-rr50` |
|---|---|---|---|
| en | 8 | -0.009 | +0.166 |
| vi+ | 29 | -0.016 | +0.011 |
| vi- | 13 | +0.005 | +0.005 |

`xl` variant (every query translated into the other language by an LLM, not reviewed; descriptive):

| System | nDCG@10 | Δ | 95% CI | p | W/T/L |
|---|---|---|---|---|---|
| `hybrid-e5-small` | 0.332 | | | | |
| `c3-e5-tr` | 0.371 | +0.039 | [+0.020, +0.059] | **0.0008** | 25/15/10 |
| `hybrid-e5-small-k2-n50-l256` | 0.566 | | | | |
| `c3-e5-tr-rr50` | 0.626 | +0.060 | [+0.024, +0.104] | **0.0005** | 19/25/6 |

Comparison tables: `compare-*.md`.

**Decision.**
- **`current-best` stays.** The first stage does not gain on nDCG@10 (−0.009, CI includes 0).
- **The expected secondary effect is there.** `xl_recall@50` doubles (0.071 → 0.143, p 0.011): the translated field brings English sections into the candidate list of Vietnamese queries.
- **Through the reference reranker the gain misses the test narrowly** (+0.034, CI [+0.003, +0.075], p 0.060), and all of it is in the 8 English queries (+0.166).
- **Under the small reranker (K4)** the same field adds +0.005 to K3's pick, not significant.
- On the `xl` variant the gain is significant at both stages. That variant is an LLM translation of the dev queries and nobody reviewed it, so it supports the direction and decides nothing.

**What the run files show** (counted over the top 50 of the first stage, relevant = grade ≥ 1):
- **Vietnamese queries (42).** English sections go from 9 to 74 of the 2,100 places. 9 relevant English sections enter. On the Vietnamese side 17 relevant sections leave and 10 enter. In the top 10 the trade is worse (2 English sections enter, neither relevant; 12 relevant Vietnamese sections leave, 7 enter), which is the small loss on `vi+` without a reranker.
- **English queries (8).** The effect is not the one the card expected. 7 relevant Vietnamese-labelled sections enter the top 50, 4 of them bilingual repair cards, among them grade-2 sections of `q-dev-008` and `q-dev-013`, the two queries the error analysis files under "too deep". The reranker lifts them: `en` +0.166. A likely cause, not checked: the English chunks are longer now, BM25 length normalization lowers their scores for English queries, and the bilingual cards move up.

**If this is taken further:**
- adoption needs a KB version built with the field, and a member's review of the translations (wrong part names add noise terms);
- dev has 8 English queries; whether the gain on them is real needs the test set or more English dev queries.
