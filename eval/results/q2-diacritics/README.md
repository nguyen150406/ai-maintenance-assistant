# q2-diacritics (Q2, queries typed without diacritics; RQ1)

- Question: 13 of the 50 dev queries are Vietnamese typed without diacritics (`vi-`). BM25 already folds diacritics. The dense retriever and the reranker do not: In K1 and K2 the rerankers lost on `vi-` on average (descriptive, n = 13; not every reranker and depth, and mixed per query). Does restoring the diacritics of the query, or indexing unaccented copies of the chunks, recover those queries?
- Baseline: `hybrid-e5-small` (`current-best`). Through the reranker: `hybrid-e5-small-k2-n50-l256`.
- Candidates, first stage (5, one table, Holm across them):
  - `q2-vit5-fuse`, `q2-vit5-replace`: restore with `nrl-ai/vn-diacritic-vit5-base` (ViT5-base, 226M). `fuse` searches the typed and the restored wording and fuses all rankings; `replace` searches the restored wording only.
  - `q2-bigram-fuse`, `q2-bigram-replace`: restore with `kb-bigram`, unigram and bigram counts of the KB's own chunks (Viterbi, no model).
  - `q2-folded`: no restoration; the dense index also holds a copy without diacritics of every accented chunk, and a section keeps its best score.
- Candidates, through the reference reranker (3, a second table): `q2-vit5-fuse-rr50`, `q2-bigram-fuse-rr50`, `q2-folded-rr50`. With a restorer the reranker reads the restored wording.
- A restorer runs only on queries that `analyze.unaccented_vietnamese` detects, and may change diacritics only; any other change is dropped word by word.
- In `fuse` mode BM25 `syllable+fold` returns the same ranking for both wordings, so the fusion counts BM25 twice and each dense ranking once.
- Fixed: index `kb-2026-12-10-53593f`, dev split, no filter. Also run on the `nodiac` variant: the 29 accented Vietnamese queries with their diacritics removed, same qrels.
- Primary metric: nDCG@10 on dev. Only 13 dev queries can change, so the dev test has little power; the `nodiac` variant (29 queries that can all change) is reported with the same test as supporting evidence. Its ceiling is the same 29 queries with their original diacritics, read from the dev runs.
- Secondary: nDCG@10 of the `vi-` stratum, recall@50, judged@10, the rewrites themselves (saved in each result file), added latency per query.
- Measured before this card, on query text only (no qrels): on the 29 `nodiac` variants, ViT5 restores 261 of 326 words (0.80; 4 of 29 queries fully) in 177 ms p50 / 280 ms p95; `kb-bigram` restores 266 of 326 (0.82; 6 of 29 fully) in under 1 ms. ViT5's errors fall on content words ("không chạy" → "không cháy", "cục nóng" → "cực nóng"); `kb-bigram` gets domain words right and misses general words absent from the KB. The detector finds 41 of the 42 unaccented Vietnamese queries (dev and variants) and none of the 87 others.
- Pooling: the top 10 of every run on both query sets is pooled and labelled before the numbers are read.
- Expected effect and why: on `nodiac`, restoration recovers part of the dense retriever's loss; `fuse` is safer than `replace` because a wrong restoration ("cháy" for "chạy") only adds a ranking. Through the reranker the gain should be larger: the reranker's loss on `vi-` is what K1 and K2 saw. `q2-folded` helps the dense side only, and its reranker still reads the unaccented query.
- Decision rule: Holm p < 0.05 and CI excludes 0 on dev, within the 2 s budget; else `current-best` stays. A candidate that is only significant on `nodiac` is reported as such and not adopted alone.
- Cost: no download left; ViT5 runs once per unaccented query (cached); `q2-folded` embeds about 1,000 extra passages with e5-small; reranker pairs on MPS; no LLM call.
- Result (after the run): below.

## Result (dev, 50 queries, harness commit 9ab20cd, not dirty, qrels c193d09b)

judged@10 = 1.000 for every run, on dev and on `nodiac`. First-stage latency: `--latency --device cpu` on an Apple M4, run alone. The `-rr50` runs read cached reranker scores and are not timed.

First stage, against `hybrid-e5-small` (Holm across the five):

| System | nDCG@10 | Δ | 95% CI | p (Holm) | W/T/L | MDE | `vi-` Δ (13) | M4 CPU p50 / p95 |
|---|---|---|---|---|---|---|---|---|
| `hybrid-e5-small` | 0.438 | | | | | | | 10 ms / 11 ms |
| `q2-vit5-fuse` | 0.453 | +0.015 | [-0.008, +0.051] | 0.996 | 7/40/3 | 0.045 | +0.059 | 10 ms / 212 ms |
| `q2-vit5-replace` | 0.443 | +0.005 | [-0.026, +0.048] | 0.996 | 5/39/6 | 0.053 | +0.019 | 11 ms / 200 ms |
| `q2-bigram-fuse` | 0.470 | +0.033 | [+0.004, +0.072] | 0.238 | 9/40/1 | 0.050 | +0.126 | 10 ms / 21 ms |
| `q2-bigram-replace` | 0.474 | +0.036 | [-0.001, +0.084] | 0.439 | 6/39/5 | 0.062 | +0.138 | 11 ms / 15 ms |
| `q2-folded` | 0.412 | -0.026 | [-0.070, +0.009] | 0.723 | 11/32/7 | 0.057 | -0.131 | 14 ms / 30 ms |

The restorers leave `en` and `vi+` unchanged (Δ 0.000). `q2-folded` changes them slightly (`en` +0.031, `vi+` +0.005), because its index holds extra vectors.

The same on `nodiac` (29 queries, all unaccented):

| System | nDCG@10 | Δ | 95% CI | p (Holm) | W/T/L | MDE |
|---|---|---|---|---|---|---|
| `hybrid-e5-small` | 0.365 | | | | | |
| `q2-vit5-fuse` | 0.450 | +0.085 | [+0.034, +0.139] | **0.024** | 17/6/6 | 0.076 |
| `q2-vit5-replace` | 0.471 | +0.107 | [+0.022, +0.190] | 0.059 | 19/2/8 | 0.123 |
| `q2-bigram-fuse` | 0.442 | +0.078 | [+0.027, +0.129] | **0.025** | 19/4/6 | 0.074 |
| `q2-bigram-replace` | 0.461 | +0.097 | [+0.021, +0.171] | 0.059 | 19/2/8 | 0.109 |
| `q2-folded` | 0.347 | -0.018 | [-0.076, +0.039] | 0.546 | 12/3/14 | 0.083 |

Through the reference reranker, against `hybrid-e5-small-k2-n50-l256` (Holm across the three):

| System | dev nDCG@10 | Δ | 95% CI | p (Holm) | W/T/L | `vi-` Δ (13) | `nodiac` nDCG@10 | Δ | 95% CI | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|
| `hybrid-e5-small-k2-n50-l256` | 0.590 | | | | | | 0.467 | | | |
| `q2-vit5-fuse-rr50` | 0.645 | +0.056 | [+0.002, +0.120] | 0.165 | 8/38/4 | +0.215 | 0.643 | +0.176 | [+0.092, +0.264] | **0.0006** |
| `q2-bigram-fuse-rr50` | **0.666** | **+0.077** | [+0.022, +0.142] | **0.017** | 10/38/2 | +0.295 | 0.641 | +0.173 | [+0.072, +0.269] | **0.0020** |
| `q2-folded-rr50` | 0.596 | +0.006 | [-0.007, +0.023] | 0.493 | 5/39/6 | -0.008 | 0.461 | -0.006 | [-0.044, +0.036] | 0.775 |

How much of the loss comes back (the 29 `nodiac` queries; their accented originals are the ceiling):

| Stage | With diacritics | Without | Restored (`kb-bigram`, fuse) | Share of the loss recovered |
|---|---|---|---|---|
| First stage (`hybrid-e5-small`) | 0.516 | 0.365 | 0.442 | about half |
| bge-reranker, top 50 | 0.727 | 0.467 | 0.641 | about two thirds |
| mMiniLM, top 50 (K3) | 0.607 | 0.377 | 0.528 | about two thirds |

Comparison tables: `compare-*.md`; stages per query: `errors-q2-bigram-fuse-rr50-*.md`; the rewrites: the `rewrites` field of each result file.

**Decision.**
- **First stage: `current-best` stays.** No candidate passes on dev. The closest is `q2-bigram-fuse` (+0.033, CI [+0.004, +0.072], p 0.048 before Holm, 0.238 after). On `nodiac`, `q2-vit5-fuse` and `q2-bigram-fuse` are significant (Holm p 0.024 and 0.025). By the card's rule that is reported and not adopted alone.
- **Through the reranker: `q2-bigram-fuse-rr50` passes on dev** (+0.077, Holm p 0.017) and on `nodiac` (+0.173, Holm p 0.0020). bge-reranker is outside the latency budget, so this does not change `current-best`. It settles the question K1 and K2 left: a reranker needs the restorer in front. K3 and K4 use it with the small reranker.
- **`q2-folded` is dropped.** Unaccented copies in the dense index do not help (dev −0.026, `vi-` −0.131), and the reranker still reads the unaccented query (+0.006).
- **`fuse` over `replace`.** The means are close; `replace` has the wider spread (MDE 0.062 against 0.050 on dev, 8 losses against 6 on `nodiac`), as expected when a wrong restoration replaces the query.
- **`kb-bigram` over ViT5.** Their results are close and were not tested against each other. `kb-bigram` takes under 1 ms and needs no model; in `fuse` mode the second query encoding adds about 10 ms (p95 21 ms). ViT5 adds about 200 ms to each unaccented query (p95 212 ms).

**What the rewrites and the per-query differences show.**
- 12 of the 13 `vi-` dev queries are rewritten; `q-dev-010` ("reset tivi samsung") has nothing to restore. On `nodiac`, `kb-bigram` restores 6 of the 29 queries exactly and ViT5 4.
- **Restoration fixes the reranker's `vi-` failures.** With `q2-bigram-fuse-rr50` all 13 `vi-` dev queries have a grade-2 section in the top 3 (7 before; 3 were ranked below 10). On `nodiac`: 25 of 29, from 17. Through bge-reranker:
  - `q-dev-011` ("thao tam loc bui dieu hoa ra rua sao cho dung") 0.00 → 0.91;
  - `q-dev-016` ("tivi samsung UA55KU6400 xem dc vai phut la tu tat") 0.16 → 0.95;
  - `q-dev-040` ("tivi bi tre tieng") 0.00 → 0.80;
  - `q-dev-028` 0.21 → 0.84.
- **`kb-bigram` errors** fall on general words that the KB rarely uses: "xuống sản hoai" (sàn hoài), "tủ đầu ra" (từ đâu ra), "cụ báo lỗi hoai" (cứ … hoài), "16 do vấn" (16 độ vẫn), "chữa chữa" (chua chua). It expands "ko" and "dc".
- **ViT5 errors** fall on domain words: "bão OE" (báo), "lõi A3" (lỗi), "từ tắt" (tự tắt), "từ lạnh sang não" (tủ lạnh sáng nào), "không cháy" (không chạy). It keeps "ko" and "dc".
- **An error code can be destroyed.** On `nodiac`, "may giat cu hien dE" becomes "máy giặt cụ hiện để" with `kb-bigram`: the code `dE` is read as a word. Its first grade-2 section is at rank 5 in the baseline's first stage and at rank 34 after restoration and reranking. ViT5 writes "đE". In `fuse` mode the typed wording is still searched, but the reranker reads the restored one.

**Options for later (not candidates of this card):**
- keep tokens that look like codes (capital letters or digits) out of the restorer;
- add general Vietnamese word counts to `kb-bigram`, for the words the KB lacks;
- give the reranker the typed and the restored wording and keep the better score.
Each needs its own card, and each changes the restorer after dev was read: the test set is where they count.
