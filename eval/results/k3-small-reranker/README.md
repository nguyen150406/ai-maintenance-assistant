# k3-small-reranker (K3, a reranker inside the latency budget; RQ3)

- Question: K2 kept `current-best` because bge-reranker-v2-m3 takes 9–42 s p95 on a laptop CPU for a gain of up to +0.144. Does a small multilingual cross-encoder keep a significant gain within the 2 s p95 budget?
- Baseline: `hybrid-e5-small` (`current-best`). Reference, outside the budget: `hybrid-e5-small-k2-n50-l256`.
- Reranker: `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` (118M parameters, Apache-2.0, trained on mMARCO, which includes Vietnamese), max length 256.
- Candidates (4, one table with the reference, Holm across the five):
  - `k3-minilm-n20`, `k3-minilm-n50`: top 20 and top 50 sections.
  - `k3-minilm-int8-n50`: top 50 with the int8 ONNX build (onnxruntime).
  - `k3-minilm-n50-bigram`: top 50, with Q2's `kb-bigram` restorer in `fuse` mode in front (the reranker reads the restored wording). `kb-bigram` is chosen here, before Q2's numbers, because it adds no latency.
- Fixed: index `kb-2026-12-10-53593f`, dev split, no filter. Also run on the `nodiac` variant (descriptive).
- Latency: `--latency --device cpu`, reranker cache off, on an Apple M4 laptop (10 cores), nothing else running. K1 and K2 timed on an AMD Ryzen 7 7435HS; bge-reranker-v2-m3 costs about 116 ms per pair on the M4 against about 550 ms there, so the M4 is about 4.7 times faster on this work. A setting passes only if it fits 2 s on the slower laptop too; this card can measure the M4 and estimate the Ryzen, and the Ryzen number has to be measured there (`onnx_file: onnx/model_quint8_avx2.onnx` for the int8 build on x86).
- Measured before this card (timing only, 53 pairs, length 256, M4 CPU): mMiniLM fp32 0.8 s (15 ms per pair); its int8 arm64 build 1.1 s, slower than fp32 on this chip; bge-reranker 6.2 s. Spearman of int8 against fp32 scores: 0.993.
- Primary metric: nDCG@10. Secondary: CPU latency p50 and p95, nDCG@10 by language (`vi-` is where rerankers lost), MRR@10, judged@10.
- Pooling: the top 10 of every run is pooled and labelled before the numbers are read.
- Expected effect and why: mMiniLM-L12 is well below bge-reranker-v2-m3 on multilingual benchmarks, so a gain of about half of K2's is plausible: within the MDE at top 20, possibly significant at top 50. Top 50 is expected near 0.8 s on the M4 and 3–4 s on the Ryzen in fp32; top 20 about 1.5 s there. The restorer should remove part of the `vi-` loss.
- Decision rule: a setting replaces the baseline if Holm p < 0.05, the 95% CI excludes 0, and p95 ≤ 2 s on the reference laptop. If several pass, the fastest among those within the MDE of the best. Otherwise `current-best` stays. This card proposes; `current-best.yaml` changes in its own PR after the Ryzen timing.
- Cost: no download left; about 2,700 pairs per top-50 run; 4 CPU latency runs of about 1 minute each; no LLM call.
- Result (after the run): below.
