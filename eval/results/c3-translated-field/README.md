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
