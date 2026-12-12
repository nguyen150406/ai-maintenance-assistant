# q2-diacritics (Q2, queries typed without diacritics; RQ1)

- Question: 13 of the 50 dev queries are Vietnamese typed without diacritics (`vi-`). BM25 already folds diacritics. The dense retriever and the reranker do not: K1 and K2 found that every reranker loses on `vi-`. Does restoring the diacritics of the query, or indexing unaccented copies of the chunks, recover those queries?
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
