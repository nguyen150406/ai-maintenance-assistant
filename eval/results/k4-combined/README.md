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

## Result (dev, 50 queries, harness commit 9ab20cd, not dirty, qrels c193d09b)

judged@10 = 1.000 for every run, on dev and on `nodiac`. Latency: `--latency --device cpu`, reranker cache off, Apple M4 (torch uses 4 threads), run alone.

Against `hybrid-e5-small` (Holm across the five rows):

| System | nDCG@10 | Δ | 95% CI | p (Holm) | W/T/L | MDE | M4 CPU p50 / p95 |
|---|---|---|---|---|---|---|---|
| `hybrid-e5-small` | 0.438 | | | | | | 11 ms / 12 ms |
| `k3-minilm-n50-bigram` (K3's pick) | 0.551 | +0.113 | [+0.067, +0.162] | **0.0005** | 34/5/11 | 0.070 | 752 ms / 905 ms |
| `k4-minilm-n20-bigram` | 0.513 | +0.075 | [+0.034, +0.119] | **0.0008** | 30/5/15 | 0.061 | 335 ms / 386 ms |
| `k4-m3-minilm-n50-bigram` | 0.571 | +0.133 | [+0.077, +0.194] | **0.0005** | 32/5/13 | 0.085 | 759 ms / 889 ms |
| `k4-tr-minilm-n50-bigram` | 0.556 | +0.118 | [+0.065, +0.175] | **0.0005** | 34/4/12 | 0.080 | 704 ms / 842 ms |
| `q2-bigram-fuse-rr50` (reference) | 0.666 | +0.228 | [+0.164, +0.293] | **0.0005** | 41/4/5 | 0.093 | not timed (bge-reranker: 5.4 s / 6.8 s in K3) |

Against `k3-minilm-n50-bigram` (Holm across the three candidates):

| System | nDCG@10 | Δ | 95% CI | p | p (Holm) | W/T/L | MDE | `xl_recall@10` |
|---|---|---|---|---|---|---|---|---|
| `k3-minilm-n50-bigram` | 0.551 | | | | | | | 0.041 |
| `k4-minilm-n20-bigram` | 0.513 | -0.038 | [-0.070, -0.009] | 0.019 | 0.057 | 13/14/23 | 0.045 | 0.018 |
| `k4-m3-minilm-n50-bigram` | 0.571 | +0.020 | [-0.020, +0.067] | 0.408 | 0.817 | 12/22/16 | 0.064 | 0.118 |
| `k4-tr-minilm-n50-bigram` | 0.556 | +0.005 | [-0.032, +0.049] | 0.848 | 0.848 | 11/24/15 | 0.059 | 0.094 |

Δ nDCG@10 by language (descriptive):

| Language | n | K3's pick vs baseline | `n20` vs baseline | `m3` vs baseline | `tr` vs baseline | `n20` vs K3's pick | `m3` vs K3's pick | `tr` vs K3's pick |
|---|---|---|---|---|---|---|---|---|
| en | 8 | +0.112 | +0.040 | +0.248 | +0.218 | -0.072 | +0.137 | +0.106 |
| vi+ | 29 | +0.091 | +0.055 | +0.101 | +0.101 | -0.036 | +0.009 | +0.010 |
| vi- | 13 | +0.164 | +0.142 | +0.136 | +0.095 | -0.022 | -0.029 | -0.070 |

`nodiac` variant (29 queries; descriptive). Baseline 0.365:

| System | nDCG@10 | Δ vs baseline | 95% CI | p (Holm) | Δ vs K3's pick | 95% CI | p (Holm) |
|---|---|---|---|---|---|---|---|
| `k3-minilm-n50-bigram` | 0.528 | +0.163 | [+0.086, +0.239] | **0.0009** | | | |
| `k4-minilm-n20-bigram` | 0.523 | +0.158 | [+0.084, +0.229] | **0.0009** | -0.005 | [-0.026, +0.016] | 0.987 |
| `k4-m3-minilm-n50-bigram` | 0.539 | +0.174 | [+0.100, +0.245] | **0.0008** | +0.011 | [-0.009, +0.038] | 0.987 |
| `k4-tr-minilm-n50-bigram` | 0.505 | +0.141 | [+0.075, +0.203] | **0.0009** | -0.023 | [-0.063, +0.013] | 0.916 |
| `q2-bigram-fuse-rr50` | 0.641 | +0.276 | [+0.192, +0.359] | **0.0005** | | | |

Comparison tables: `compare-hybrid-e5-small-*.md`, `compare-k3-minilm-n50-bigram-*.md`; stages per query: `errors-k3-minilm-n50-bigram-*.md`.

**Decision.**
- **Quality.** All four small-reranker settings with the restorer pass against the baseline (Holm p ≤ 0.0008, every CI above 0).
- **Budget on the M4.** All four fit: 386–905 ms p95.
- **More complex first stages are not proposed.** Neither bge-m3 (+0.020, Holm p 0.82) nor the translated field (+0.005, Holm p 0.85) is significantly better than K3's pick, which is the card's condition.
- **Top 20 or top 50.** The rule takes the fastest setting within the MDE of the best. Top 20 is 0.038 below top 50 and the MDE of that comparison is 0.045, so read literally the rule takes `k4-minilm-n20-bigram`. But the CI of the difference is [-0.070, -0.009]: it excludes 0 (p 0.019; Holm p 0.057 across the three). Top 20 is probably worse by a few hundredths, not equal.
- **Ryzen estimate** (M4 time × 5.3, the ratio corrected in K3): top 20 about 2.0 s p95, top 50 about 4.4–4.8 s. Top 20 sits on the limit; an estimate cannot decide it.
- **Proposal.** `current-best` stays `hybrid-e5-small` until the reference laptop is timed. Then:
  - if the reference laptop is in the M4's class: `k3-minilm-n50-bigram` (both depths fit, and top 50 is the better one);
  - if it is the Ryzen: `k4-minilm-n20-bigram`, provided its measured p95 is at most 2 s there, in fp32 or with the AVX2 int8 build.

**What the per-query differences show.**
- **Depth still matters with the restorer, mostly outside `vi-`.** Top 20 loses on queries such as these; the likely reason is relevant sections between ranks 21 and 50 of the first stage, out of its reach (not checked query by query):
  - `q-dev-002` ("may giat lg bao OE") 0.77 → 0.36;
  - `q-dev-038` ("tivi bị chớp hình") 0.72 → 0.41;
  - `q-dev-024` (English, washer door stays locked) 0.83 → 0.53;
  - `q-dev-026` 0.68 → 0.45.
  It gains on a few `vi-` queries, where fewer candidates leave less room for the reranker's errors: `q-dev-023` 0.65 → 0.78, `q-dev-028` 0.57 → 0.68, `q-dev-040` 0.00 → 0.23. On `nodiac` the two depths are equal (−0.005).
- **bge-m3 and the translated field help the English queries**, as in L1 and C3: `en` +0.137 and +0.106 over K3's pick, and `xl_recall@10` rises from 0.041 to 0.118 and 0.094. The two English queries whose answers are Vietnamese sections at ranks 58–71 of the e5 first stage enter the top 50: `q-dev-008` 0.00 → 0.78 with both, `q-dev-013` 0.04 → 0.46 and 0.35.
- **They give part of it back on `vi-`** (−0.029 and −0.070): `q-dev-011` 0.91 → 0.67 and 0.56; `q-dev-028` 0.57 → 0.36 with the translated field. With 8 English queries on dev the net gain is inside the noise. On a query mix with more English it could be real: that needs the test set or more English dev queries, not another run here.
- **The better reranker is still worth more than any first stage tried.** The same restorer under bge-reranker scores 0.666, 0.115 above K3's pick, at about 8 times the latency on the M4.

**Update 2026-12-18:** the team chose the M4 class of laptop, so `k3-minilm-n50-bigram` (top 50) became `current-best`; top 20 stays the fallback for a slower machine.
