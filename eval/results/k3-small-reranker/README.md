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
- Primary metric: nDCG@10. Secondary: CPU latency p50 and p95, nDCG@10 by language (`vi-` is the stratum where the K1 and K2 rerankers lost on average), MRR@10, judged@10.
- Pooling: the top 10 of every run is pooled and labelled before the numbers are read.
- Expected effect and why: mMiniLM-L12 is well below bge-reranker-v2-m3 on multilingual benchmarks, so a gain of about half of K2's is plausible: within the MDE at top 20, possibly significant at top 50. Top 50 is expected near 0.8 s on the M4 and 3–4 s on the Ryzen in fp32; top 20 about 1.5 s there. The restorer should remove part of the `vi-` loss.
- Decision rule: a setting replaces the baseline if Holm p < 0.05, the 95% CI excludes 0, and p95 ≤ 2 s on the reference laptop. If several pass, the fastest among those within the MDE of the best. Otherwise `current-best` stays. This card proposes; `current-best.yaml` changes in its own PR after the Ryzen timing.
- Cost: no download left; about 2,700 pairs per top-50 run; 4 CPU latency runs of about 1 minute each; no LLM call.
- Result (after the run): below.

## Result (dev, 50 queries, harness commit 9ab20cd, not dirty, qrels c193d09b)

judged@10 = 1.000 for every run, on dev and on `nodiac`. Latency: `--latency --device cpu`, reranker cache off, Apple M4 (torch uses 4 threads), run alone. Holm across the five systems below the baseline.

| System | nDCG@10 | Δ | 95% CI | p (Holm) | W/T/L | MDE | M4 CPU p50 / p95 |
|---|---|---|---|---|---|---|---|
| `hybrid-e5-small` | 0.438 | | | | | | 9 ms / 10 ms |
| `k3-minilm-n20` | 0.466 | +0.028 | [-0.014, +0.070] | 0.197 | 25/6/19 | 0.060 | 318 ms / 359 ms |
| `k3-minilm-n50` | 0.490 | +0.052 | [-0.004, +0.106] | 0.187 | 30/4/16 | 0.079 | 685 ms / 836 ms |
| `k3-minilm-int8-n50` | 0.489 | +0.051 | [-0.002, +0.103] | 0.187 | 28/4/18 | 0.076 | 874 ms / 970 ms |
| `k3-minilm-n50-bigram` | **0.551** | **+0.113** | [+0.067, +0.162] | **0.0005** | 34/5/11 | 0.070 | 678 ms / 822 ms |
| `hybrid-e5-small-k2-n50-l256` (reference) | 0.590 | +0.152 | [+0.074, +0.224] | **0.0008** | 37/5/8 | 0.108 | 5.44 s / 6.77 s |

- **The baseline moved.** `hybrid-e5-small` is 0.438 here and 0.445 in K2: the qrels grew by 947 pairs in this round (the L1, C3, Q2, K3 and K4 pools). The baseline's ranking is the same; the new relevant sections raise the ideal ranking it is scored against.
- **Latency ratio, corrected.** The card's 4.7 came from a 53-pair timing. The same system on both laptops gives a better figure: `hybrid-e5-small-k2-n50-l256` takes 5.44 s / 6.77 s here and 29.1 s / 35.9 s on the Ryzen (K2), so the M4 is about 5.3 times faster. Estimated Ryzen p95: top 50 about 4.4 s, top 20 about 1.9 s. These are estimates: the ratio comes from a model five times larger, and K2 saw about 20 % spread between sessions on that laptop.
- **Measurement spread.** `k3-minilm-n50-bigram` was timed again in the K4 folder: 752 ms / 905 ms. About 10 % between runs on this laptop.
- **int8.** The arm64 int8 build is slower than fp32 on this chip (970 ms against 836 ms p95) at the same quality (0.489 against 0.490). It is of no use on Apple Silicon. The x86 build (`onnx/model_quint8_avx2.onnx`) is a different file and has to be timed on x86.
- **Comparison tables.** `compare-hybrid-e5-small-*.md`; stages per query: `errors-k3-minilm-n50-dev.md`.

Δ nDCG@10 by language (descriptive):

| Language | n | `n20` | `n50` | `int8-n50` | `n50-bigram` | reference |
|---|---|---|---|---|---|---|
| en | 8 | +0.040 | +0.112 | +0.107 | +0.112 | +0.176 |
| vi+ | 29 | +0.055 | +0.091 | +0.083 | +0.091 | +0.211 |
| vi- | 13 | -0.040 | -0.072 | -0.056 | **+0.164** | +0.004 |

By query type:

| Query type | n | `n20` | `n50` | `int8-n50` | `n50-bigram` | reference |
|---|---|---|---|---|---|---|
| ambiguous | 4 | +0.127 | +0.098 | +0.062 | +0.271 | +0.327 |
| error_code | 8 | +0.089 | +0.165 | +0.181 | +0.138 | +0.261 |
| how_to | 5 | +0.004 | -0.028 | -0.033 | +0.058 | -0.043 |
| model_specific | 3 | +0.035 | +0.056 | +0.062 | +0.254 | +0.017 |
| symptom | 30 | +0.002 | +0.029 | +0.027 | +0.081 | +0.145 |

`nodiac` variant (the 29 accented Vietnamese queries typed without diacritics; descriptive):

| System | nDCG@10 | Δ | 95% CI | p (Holm) | W/T/L | MDE |
|---|---|---|---|---|---|---|
| `hybrid-e5-small` | 0.365 | | | | | |
| `k3-minilm-n20` | 0.389 | +0.024 | [-0.047, +0.095] | 1.000 | 16/2/11 | 0.104 |
| `k3-minilm-n50` | 0.377 | +0.012 | [-0.080, +0.100] | 1.000 | 14/2/13 | 0.129 |
| `k3-minilm-int8-n50` | 0.384 | +0.020 | [-0.070, +0.107] | 1.000 | 16/2/11 | 0.127 |
| `k3-minilm-n50-bigram` | 0.528 | +0.163 | [+0.086, +0.239] | **0.0020** | 22/1/6 | 0.110 |
| `hybrid-e5-small-k2-n50-l256` | 0.467 | +0.103 | [+0.036, +0.173] | **0.024** | 20/0/9 | 0.100 |

**Decision.**
- **Quality.** One candidate passes: `k3-minilm-n50-bigram` (Holm p 0.0005, CI [+0.067, +0.162]). mMiniLM alone does not pass at top 20 or top 50: both CIs include 0.
- **Budget.** It takes 822–905 ms p95 on the M4, inside 2 s. On the Ryzen the estimate is about 4.4 s, outside. The rule asks for 2 s on the reference laptop, so this card cannot close it.
- **`current-best` stays `hybrid-e5-small`** until the timing on the reference laptop exists. Proposal: `k3-minilm-n50-bigram` replaces it if the reference laptop is in the M4's class. K4 measures the top 20 version for the slower laptop.
- **Update 2026-12-18.** The team set the latency budget on the M4 class of laptop and dropped the Ryzen timing, so the proposal applies: `current-best.yaml` = `k3-minilm-n50-bigram`.
- For scale: the pick keeps about three quarters of the reference reranker's gain (+0.113 of +0.152) at about one eighth of its time. The difference between the two was not tested.
- **Update 2026-12-18, restorer fix.** The kb-bigram restorer now keeps a short word with a capital after its first letter as typed (`dE`, `OE`, `SUD`: error codes), and still scores its neighbours with the lowercase form. Before, `may giat cu hien dE` became `… để`. Rerun of `k3-minilm-n50-bigram`: dev unchanged (0.5513); `nodiac` 0.528 → 0.559, all from one query (q-dev-025: 0.00 → 0.89). Descriptive, n = 1; no other rewrite changed.

**What the per-query differences show.**
- **The restorer is what makes the small reranker pass.** `n50` and `n50-bigram` are identical on `en` and `vi+` (the restorer only touches queries detected as unaccented Vietnamese). On `vi-` the difference is −0.072 against +0.164. mMiniLM without it loses on `vi-`, as the K1 and K2 rerankers did on average (descriptive, n = 13; not every reranker and depth lost, and per query the results are mixed):
  - `q-dev-011` ("thao tam loc bui dieu hoa ra rua sao cho dung"; baseline 0.72): 0.48 without the restorer, 0.91 with it;
  - `q-dev-016` ("tivi samsung UA55KU6400 xem dc vai phut la tu tat"; 0.36): 0.23 → 0.82;
  - `q-dev-019` ("may cu bi chay nuoc xuong san hoai"; 0.21): 0.00 → 0.69;
  - `q-dev-042` (0.48): 0.23 → 0.62.
- **A wrong restoration still costs.** `q-dev-045` ("… de 16 do van thay nong", restored as "để 16 do vấn thấy nóng"; baseline 0.33) ends at 0.14 with Panasonic refrigerator pages on top. `q-dev-049` ("boc mui chua chua" restored as "chữa chữa"; 0.56) ends at 0.46.
- **Some losses are the reranker's own.** `q-dev-040` ("tivi bi tre tieng") is restored exactly, and the first stage then has its one grade-2 section at rank 1 (rank 19 before). mMiniLM moves it to rank 18; bge-reranker keeps it in the top 3 (Q2: 0.80).
- **One query goes the other way.** `q-dev-005` ("loi A3 dieu hoa daikin") scores 0.83 without the restorer and 0.60 with it, although the restored wording is right. Not explained.
- **Depth.** Without the restorer top 50 is 0.024 above top 20 (not tested against each other). K4 repeats the comparison with the restorer.
- **Against the reference.** mMiniLM gains less than bge-reranker on `vi+` (+0.091 against +0.211) and on symptom queries (+0.081 against +0.145 with the restorer). On `q-dev-022`, which has no grade-2 section in the KB, bge-reranker puts the grade-1 sections on top (0.77) and mMiniLM none (0.00).

**Open, and needed before `current-best` changes:**
- the p95 of `k3-minilm-n50-bigram` and of the top 20 version on the reference laptop, in fp32 and with the AVX2 int8 build;
- the team's choice of the laptop that defines the 2 s budget.
