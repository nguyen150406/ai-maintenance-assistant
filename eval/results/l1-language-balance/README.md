# l1-language-balance (L1, language balance of the dense retriever; RQ1)

- Question: 28 of the 50 dev queries have a relevant section in the other language (English iFixit guides for Vietnamese queries, Vietnamese pages for English ones). Does a dense retriever with less language bias bring those sections into the candidate list, and does that raise nDCG@10 once a reranker reads the list?
- Baseline: `hybrid-e5-small` (`current-best`). Through the reranker: `hybrid-e5-small-k2-n50-l256` (K2's best quality setting).
- Candidates, first stage (4, one table, Holm across them). BM25 `syllable+fold` and RRF k=60 stay; only the dense side changes:
  - `l1-e5-split`: e5-small, one dense ranking per chunk language (`vi`, `en`), fused with BM25. Every query gets candidates from both languages.
  - `l1-e5-center`: e5-small with each language's centroid offset removed from the chunk vectors (`center: language`, alpha 1); the query vector is not changed.
  - `l1-bge-m3`: bge-m3 instead of e5-small (the same configuration as R3's `hybrid-bge-m3`, under an L1 name).
  - `l1-qwen3`: Qwen3-Embedding-0.6B instead of e5-small.
- Candidates, through the reference reranker (4, a second table): the same four with `-rr50` (bge-reranker-v2-m3, top 50, length 256), against `hybrid-e5-small-k2-n50-l256`.
- Fixed: index `kb-2026-12-10-53593f`, dev split (50 queries), no filter. Also run on the `xl` variant (every query translated into the other language by an LLM, not reviewed): descriptive only.
- Primary metric: nDCG@10, in both tables. Secondary: `xl_recall@50` and `xl_recall@10` (recall over the relevant sections in another language than the query, 28 queries), recall@50, judged@10.
- Pooling: the top 10 of every run is pooled and labelled before the numbers are read (dev labels are Claude's, evaluation plan 4.4). Pools are depth 10, so recall@50 counts judged sections only. The `-rr50` runs are there for that reason: the reranker lifts what a first stage found between ranks 11 and 50 into a top 10 that gets judged.
- Expected effect and why:
  - `split` raises `xl_recall@50` by construction (a quota per language). Without a reranker it can lower nDCG@10: for most queries the other-language list is weaker, and RRF lets it push same-language sections down.
  - `center` has a small effect: the centroid offset is one direction, and R3 found e5-small's bias in the ranking, not only in the mean.
  - bge-m3 and Qwen3 did not beat e5-small in the hybrid on nDCG@10 (R3). The open point is whether they find more cross-language sections at depth 50, which only a reranker can use.
- Decision rule: unchanged for `current-best` (first-stage table: Holm p < 0.05, CI excludes 0, within the 2 s budget). The `-rr50` table does not change `current-best`: it says which first stage to put under a reranker once one fits the budget (K3).
- Cost: no download (bge-m3 and Qwen3 chunk vectors are in the cache from R3); about 53 reranker pairs per query and run on MPS; no LLM call.
- Result (after the run): below.
