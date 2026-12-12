# k4-combined (K4, the pieces of L1, C3, Q2 and K3 put together; RQ1 and RQ3)

Written after the first numbers of L1, C3, Q2 and K3 were read, and before any K4 run. Those numbers motivate the candidates; none of the K4 systems had been run.

- Question: K3's `k3-minilm-n50-bigram` (a small reranker with accent restoration in front) is the first reranked setting that passes the quality test at under 1 s on an Apple M4. Two things are open: a setting sized for the slower reference laptop, and whether a first stage with more cross-language recall (L1, C3) adds anything under this reranker.
- Baseline: `hybrid-e5-small` (`current-best`). Second baseline, for "does it add to K3's pick": `k3-minilm-n50-bigram`.
- Candidates (3, Holm across the systems of each table):
  - `k4-minilm-n20-bigram`: K3's pick at top 20. On the Ryzen laptop of K1 and K2 the top 50 is estimated above 3 s; top 20 is estimated at about 1.5 s.
  - `k4-m3-minilm-n50-bigram`: bge-m3 instead of e5-small as the dense retriever. In L1, bge-m3 and Qwen3 raised cross-language recall@50 the most; bge-m3 is chosen because it was the better of the two through the reference reranker on dev and its query encoding is cheaper.
  - `k4-tr-minilm-n50-bigram`: C3's translated field in BM25. It adds nothing to query latency.
- Reference rows, outside the budget or already measured: `q2-bigram-fuse-rr50` (the same restorer with bge-reranker-v2-m3, top 50) and `k3-minilm-n50-bigram`.
- Fixed: index `kb-2026-12-10-53593f`, dev split (50 queries), no filter; mMiniLM (`cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`) at length 256; `kb-bigram` restorer in `fuse` mode. Also run on the `nodiac` variant (descriptive).
- Latency: `--latency --device cpu` on the Apple M4 laptop of K3 (torch uses 4 threads), nothing else running. The Ryzen figures are estimates (M4 time × 4.7, the ratio measured on bge-reranker-v2-m3 in K3) until someone times them there.
- Primary metric: nDCG@10. Secondary: CPU latency p50 and p95, nDCG@10 by language, `xl_recall@10`, judged@10.
- Pooling: the top 10 of every K4 run is pooled and labelled before the numbers are read; the qrels are then rebuilt and every experiment of this round is rerun on them.
- Expected effect and why:
  - Top 20 keeps most of the gain: the restorer's effect does not depend on depth, and K3's top 20 without a restorer was about half of top 50.
  - bge-m3 and the translated field help the 8 English queries (L1 and C3: their gains were there), so a gain of about 0.02–0.03 overall is plausible, inside the MDE. A significant difference against `k3-minilm-n50-bigram` is not expected with 50 queries.
- Decision rule: a setting replaces the baseline if Holm p < 0.05, the 95% CI excludes 0, and p95 ≤ 2 s on the reference laptop. Among those that pass, the fastest within the MDE of the best. A more complex first stage is proposed only if it is significantly better than `k3-minilm-n50-bigram`. This card proposes; `current-best.yaml` changes in its own PR after the timing on the reference laptop.
- Cost: no download; three runs of about 2,700 reranker pairs or fewer; 5 CPU latency runs of about 1 minute; no LLM call.
- Result (after the run): below.
