# k5-cascade (K5, a second reranker on the top of the first; RQ5)

- Question: an oracle reorder of `current-best`'s top 20 reaches nDCG@10 0.781, so the ranking inside the top 20 is the main loss, not recall. bge-reranker-v2-m3 reranks better than mMiniLM but is too slow on the top 50 (K2). Does bge on mMiniLM's top N only gain significantly within the 2 s budget?
- Baseline: `k3-minilm-n50-bigram` (`current-best` until this card).
- Candidates (Holm across the three): `k5-cascade-bge-n5`, `-n10`, `-n20`: the baseline, then `rerank2` = bge-reranker-v2-m3 (max_length 256) on mMiniLM's top N, same chunks and MaxP as the first reranker (new `rerank2` key in `pipeline/evaluate.py`).
- Reference, not a candidate: `q2-bigram-fuse-rr50` (bge alone on the top 50, 0.666; too slow, K2).
- Fixed: index `kb-2026-12-10-53593f`, dev; `xl` and `nodiac` variants descriptive.
- Pooling: the top 10 of the K5 runs on dev, `xl` and `nodiac`; 25 new pairs labelled by Claude with the dev rules (2 grade 2, 3 grade 1, 20 grade 0). judged@10 = 1.000 for every run. Qrels `125bc303` (4,672 pairs).
- Latency: `--latency`, caches off, Apple M4, run alone, on the CPU (`--device cpu`, as K3) and on the GPU (`--device mps`): `eval/results/k5-cascade-latency/` and `k5-cascade-latency-mps/`.
- Decision rule: Holm p < 0.05, CI excludes 0, p95 ≤ 2 s on the reference laptop; if several pass, the fastest within the MDE of the best.

## Result (dev, 50 queries, qrels 125bc303)

| System | nDCG@10 | Δ | 95% CI | p (Holm) | W/T/L | MDE | p95 CPU | p95 GPU |
|---|---|---|---|---|---|---|---|---|
| `k3-minilm-n50-bigram` | 0.551 | | | | | | 0.87 s | 0.32 s |
| `k5-cascade-bge-n5` | 0.571 | +0.020 | [+0.010, +0.030] | 0.0003 | 21/26/3 | 0.015 | 1.65 s | 0.68 s |
| `k5-cascade-bge-n10` | 0.581 | +0.030 | [+0.017, +0.043] | 0.0003 | 32/10/8 | 0.020 | 2.38 s | 1.04 s |
| `k5-cascade-bge-n20` | 0.643 | +0.092 | [+0.054, +0.135] | 0.0003 | 39/6/5 | 0.058 | 3.42 s | 1.58 s |
| `q2-bigram-fuse-rr50` (reference) | 0.666 | | | | | | | |

By language (descriptive): `en` (8) +0.036 / +0.042 / +0.054; `vi+` (29) +0.017 / +0.031 / +0.097; `vi-` (13) +0.017 / +0.019 / +0.104.

Variants (Holm across the three, descriptive): `xl` +0.009 / +0.022 / +0.041 (Holm p ≤ 0.007); `nodiac` (29 queries) +0.024 / +0.047 / +0.093 (Holm p ≤ 0.005).

- **Decision: `current-best` becomes `k5-cascade-bge-n20`.** The team set the 2 s budget on the M4 GPU (2026-12-18). On the GPU all three pass and n20 is the best by more than the MDE. On the CPU only n5 would pass.
- bge on mMiniLM's top 20 keeps most of bge-on-50's gain (0.643 against 0.666) at about half its pairs. n5 and n10 gain little because mMiniLM's top 10 already holds the sections bge would promote less often than its 11–20.
- The app must run both rerankers on the GPU (MPS on the M4); on CPU the cascade is 3.4 s p95.
- Dev labels are Claude's; the test set (members' labels) confirms.

```bash
cd data
uv run python -m pipeline eval --experiment k5-cascade --version kb-2026-12-10-53593f \
    --system ../eval/systems/k3-minilm-n50-bigram.yaml ../eval/systems/k5-cascade-bge-n{5,10,20}.yaml   # also --variant xl / nodiac
uv run python -m pipeline compare --experiment k5-cascade --baseline k3-minilm-n50-bigram \
    --systems k5-cascade-bge-n5 k5-cascade-bge-n10 k5-cascade-bge-n20 --by language
uv run python -m pipeline eval --experiment k5-cascade-latency-mps --latency --device mps --version kb-2026-12-10-53593f \
    --system ../eval/systems/k3-minilm-n50-bigram.yaml ../eval/systems/k5-cascade-bge-n{5,10,20}.yaml  # and --device cpu
```
