# Experiments log

Every experiment run so far, in one place. Details, commands and caveats are in each card (`eval/results/<folder>/README.md`). Unless stated otherwise, scores are nDCG@10 on the 50 dev queries, compared with a paired randomization test, Holm across the candidates of one card, and a 95% bootstrap CI. Dev labels are Claude's (a member's grade wins where one exists). Test results do not exist yet.

The qrels grew as pools were extended, so compare scores only within one card. The qrels hash of each card is given in the card.

## `current-best` history

| From | System | Dev nDCG@10 (qrels) | Retrieval p95 | Set by |
|---|---|---|---|---|
| Round 1 | `hybrid-e5-small`: BM25 syllable+fold + multilingual-e5-small, RRF k 60 | 0.445 | 44 ms (CPU) | E0 |
| 2026-12-18 | `k3-minilm-n50-bigram`: + kb-bigram accent restorer + mMiniLM on the top 50 | 0.551 (`c193d09b`) | 0.32 s (M4 GPU) | K3, once the budget was set on the M4 |
| 2026-12-18 | `k5-cascade-bge-n20`: + bge-reranker-v2-m3 on mMiniLM's top 20 | 0.643 (`125bc303`) | 1.58 s (M4 GPU) | K5 |
| 2026-12-18 | `q1-rules`: + filters read from the query by rules | 0.681 (`259ea690`) | 1.84 s (M4 GPU) | Q1 |
| 2026-12-18 | `k6-haiku-n20`: Claude Haiku 5.5 in place of bge on the top 20 | 0.774 (`d92a3874`) | 4.66 s (M4 GPU + API) | K6; the team chose quality over the 2 s budget |

## Retrieval

| ID | Round | Question | Result | Decision | Card |
|---|---|---|---|---|---|
| E0 | 1 | Noise floor and a first `current-best` | bm25-v1 0.338; BM25 syllable+fold 0.363; e5-small 0.419; hybrid 0.445 (+0.107, Holm p 0.007). MDE 0.09–0.10 | `current-best` = `hybrid-e5-small` | `e0-noise` (PR #30) |
| R1 | 1 | Vietnamese analyzer for BM25 | No analyzer beats `bm25-v1` after Holm; folding +0.21 on `nodiac` | Keep syllable+fold | `r1-analyzers` (PR #31) |
| R2 | 1 | BM25 k1, b by 5-fold CV | k1 0.9, b 0.4: +0.025 for BM25 alone (borderline); no change inside the hybrid | Keep the defaults | `r2-bm25` (PR #32) |
| R3 | 1 | Embedding model | e5-small 0.419; larger models not significantly better (Holm 0.21) | Keep e5-small | PR #35 (Dũng) |
| R5 | 1 | RRF / CombSum constants by CV | RRF CV −0.002, CC −0.010 | Keep RRF k 60, depth 100 | `r5-fusion` (PR #36) |
| R6 | 1 | Per-query weights, exact-match boost | Exact boost +0.026 (Holm 0.176), the gain on 10 code queries | Keep | `r6-adaptive-fusion` (PR #37) |
| Q3 | 1 | Fusion weights per query language | No gain (used the gold language) | Keep | PR #40 (Dũng) |
| K1 | 1 | Which cross-encoder on the top 20 | bge-reranker-v2-m3 0.538 (+0.093, Holm 0.004) but 21.5 s p50 on a Ryzen CPU; Qwen3 +0.056; Vietnamese_Reranker n.s. | Quality yes, too slow on CPU | `k1-rerankers` (PR #41) |
| K2 | 1 | Rerank depth and length | Top 50: 0.589 (+0.144, Holm 0.003), 34 s p50 on CPU | Too slow on CPU | `k2-rerank-depth` (PR #41) |
| L1 | 2 (12/12) | Dense language bias | bge-m3/Qwen3 raise cross-language recall@50 0.07 → 0.24–0.26; nDCG@10 unchanged | Keep e5-small | `l1-language-balance` |
| C3 | 2 | Vietnamese translation of English chunks for BM25 | Cross-language recall@50 0.07 → 0.14; nDCG −0.009 alone, +0.034 under a reranker (p 0.060) | Not adopted | `c3-translated-field` |
| Q2 | 2 | Accent restoration of the query | No first stage passes; under bge top 50 +0.077 (Holm 0.017), +0.173 on `nodiac`. kb-bigram = ViT5 at < 1 ms | The restorer goes in front of the reranker | `q2-diacritics` |
| K3 | 2 | mMiniLM as a small reranker | Alone +0.052 (n.s.); with the restorer +0.113 (Holm 0.0005), 0.551 | `current-best` (2026-12-18) | `k3-small-reranker` |
| K4 | 2 (13/12) | Top 20, bge-m3, translated field under mMiniLM | Top 20 +0.075 but 0.038 below top 50; bge-m3 +0.020, translated +0.005 (n.s.) | Keep K3 | `k4-combined` |
| — | 2 | Error analysis | Under bge, 37/50 queries have a grade-2 section in the top 3. The 13 others: unaccented (6), English queries with Vietnamese answers (3), KB gaps (2), ambiguous (1), reranker error (1) | Led to Q2, L1, C3, T1 | `error-analysis` |
| T1 | 3 (18/12) | Also search the query translated to the other language | English queries only +0.022 (Holm 0.81; +0.144 on the 8 English queries); all queries −0.021 | Keep | `t1-query-translation` |
| K5 | 3 | bge on mMiniLM's top N | n5 +0.020, n10 +0.030, n20 +0.092 (Holm 0.0003 each); p95 GPU 0.68 / 1.04 / 1.58 s | `current-best` = n20 (budget set on the M4 GPU) | `k5-cascade`, `k5-cascade-latency*` |
| C1/C2 | 3 | Chunking, metadata line, LLM context sentence | fixed200 +0.008, section +0.001, rows600 −0.014, meta +0.013, ctx −0.008 (Haiku, about 0.55 USD); no heading prefix −0.157 (significant) | Keep the chunking | `c1-chunking` |
| Q1 | 3 | Filters from slots read by rules | +0.048 [+0.013, +0.090], Holm 0.012, identical to gold slots; English +0.206. Rules vs gold: device 47/48, brand 21/21, code 7/9 | `current-best` = `q1-rules` | `q1-slots` |
| S1 | 3 | Official sources only | −0.340, 42/50 queries lose | Community sources and cards are needed | `q1-slots` |
| K6 | 3 | Claude Haiku 5.5 as a listwise reranker | In place of bge on the top 20: 0.774 (+0.093, Holm 0.0004), p95 4.66 s; thinking off +0.044, p95 3.14 s; bge then Haiku top 10 +0.048, p95 5.61 s | `current-best` = `k6-haiku-n20` (team decision). Circularity caveat: Claude labels | `k6-llm-rerank`, `k6-llm-rerank-latency` |
| — | 3 (19/12) | Error analysis on current-best: where does k6-haiku-n20 still lose the answer? | dev: 45 ok, 2 low (ambiguous `018`, `020`), 1 not retrieved (cross-language `031`), 2 KB gaps; `nodiac`: 26 of 29 ok, no unaccented-specific failure | Little left for rerankers on dev; next: clarifying questions, KB, test set | `error-analysis` (addendum) |
| Q1-LLM | 4 (20/12) | Slots from one Haiku call instead of rules | Code recall 9/9 against 7/9, no wrong value; nDCG@10 Δ 0.000 on dev and `nodiac`, +0.005 [0.000, +0.016] on `xl` (1 query); +0.9 s and 0.00013 USD per query | Keep the rule slots | `q1-llm-slots` |
| Q5 | 4 | Ablation of current-best (qrels `d92a3874`) | BM25 0.352 → hybrid 0.431 → + restoration 0.464 → + filters 0.502 → + mMiniLM 0.599 → + Haiku 0.774, each step p < 0.05 except hybrid over dense alone; without restoration −0.055 dev / −0.119 `nodiac`, without filters −0.055 dev (Holm ≤ 0.024) | Every component stays | `q5-ablation` |
| A3 | 4 | CRAG-lite: Haiku rewrites the query when the mMiniLM top score is low | Dev: no gain at any threshold (q30 +0.016, Holm 0.58), cross-validated −0.005, with Haiku on top −0.011 (p 0.72); `xl` +0.061 with Haiku on top (p 0.0013); fixes none of the 5 failing queries; 2 rounds no better (`nodiac` −0.049, p 0.015); p95 +1.7 s | Keep current-best; `xl` is a lead for a language-mismatch trigger | `a3-crag-lite` |
| A1 | 4 | Clarifying questions (≤ 2: device, brand, code) against single shot, on first turns with one slot removed, simulated users | 65 conversations / 47 queries: lookup user 0.520 → 0.603 (+0.082 [0.031, 0.134], p 0.003; level with the full query); Haiku user 0.572 (+0.052, p 0.058): raw replies add chat words; 51 % get a question they did not need | Keep slot questions, no threshold; next: merge the slot value, not the raw reply | `a1-clarifying-agent` |
| KB2 | 5 (22/12) | 586 more sources: 26 kinds of appliances instead of 4, 55 brands instead of 13. Do the old questions get worse, and are the new ones answered? | Dev, one labeller for both indexes: 0.843 → 0.838 (−0.006 [−0.067, +0.050], p 0.86). 80 draft questions on the new devices: 0.098 → 0.789, grade 2 in the top 3 for 6 → 62. Safety Gate on 240 draft messages: missed emergencies 9 → 0 of 60, technician cases 23 → 4 of 60. All labels by Haiku, unchecked | New index `kb-2026-12-22-a23a3a` for the app; earlier experiments stay on the old one | `kb2-more-appliances` |

## Answers (generation)

| ID | Question | Result | Decision | Card |
|---|---|---|---|---|
| G5 | Is the top score a signal that retrieval failed? | AUROC: RRF 0.53, bge 0.81, mMiniLM with the restorer 0.66 | The gate needs a reranker score; no threshold yet | `g5-score-signal` |
| G5 for current-best (2026-12-19) | Haiku gives no score: is the mMiniLM score before it a signal for k6-haiku-n20's top 5? | AUROC mMiniLM 0.889 [0.775, 0.977], bge (q1-rules) 0.818 [0.651, 0.955]; only 5 of 50 dev queries insufficient | Both worth a threshold experiment; the mMiniLM score is free. No threshold on dev | `g5-score-signal` (addendum) |
| G1 | Haiku 5.5 answers on the top k: prompt vi/en × k 3/5/8, LLM-only | 11–15 abstentions per setting, 4–7 of them with a grade-2 section in context | Quality waits for members' judgments | `g1-answers` |
| O1 | Abstentions with oracle context | Still 8/50, all among G1's 15; 7 had a grade-2 section in context | About half the abstentions come from the prompt (AMA-166) | `g1-answers` |
| G1 latency | Answer time, live | Thinking adaptive p50/p95 5.5/7.7 s, 13 abstentions; thinking off 3.4/4.9 s, 8 abstentions, 4 answers on irrelevant context | Not decided | `g1-latency` |
| G5 judge | Haiku as a "is the context sufficient?" gate | Refuses 0–1 of 38–40 sufficient contexts, catches 6–8 of 10–12 insufficient ones; p95 2.8–3.2 s. The `[NO_ANSWER]` prompt: 4–7 wrong refusals, 7–10 caught | Not used before ≥ 50 human labels with kappa ≥ 0.6 | `g1-answers` |
| G1 on current-best + AMA-166 (2026-12-19) | Answers on k6-haiku-n20's top 5: thinking on/off, a narrower abstention prompt (`vi-partial`) | `vi`, thinking off: refuses exactly the 3 all-grade-0 contexts, 0 of 45 sufficient; thinking on: refuses 7 contexts with a grade-2 section, answers 2 all-grade-0 contexts. `vi-partial` answers 2–3 all-grade-0 contexts | Propose `vi` + thinking off for the app (team decision); `vi-partial` not proposed; quality left to the members' sheets | `g1-answers` |
| G1 noise (2026-12-20) | Does `vi`, k 5, thinking off abstain on the same queries when rerun? | 4 runs: 3, 5, 3, 5 abstentions; `031` always, 43 never, 6 sometimes (`017`, `032`, `045` with a grade-2 section, once each); two runs differ by 2–4 decisions | "Refuses exactly 018/020/031" (G1 on current-best) holds in 1 run of 4; read a setting's abstentions from ≥ 3 live runs | `g1-noise` |
| G2 (2026-12-20) | Context: the matched chunk (±1 neighbours) instead of the full section; document order instead of best first | Input tokens: chunks −11.5 %, chunks+neighbours −1.1 %, document order 0 %. Abstentions within the 4-run spread, except `028` under document order (one run) | No change; quality pending the members' sheets | `g2-context` |
| G4 (2026-12-20) | Citations: `vi`, section level, sentence level, sentence level + validator + one repair round | Sentence coverage 0.598 → 0.731 (`vi-cite`; second run 0.733) → 0.889 with the repair (+0.164 [+0.132, +0.194]), which doubles the cost; 0 invalid markers; citation-grade differences the size of a rerun; Haiku ignores "`[NO_ANSWER]` alone", only the repair enforces it | Pending: the team's rule for reading abstentions, the members' faithfulness sheets | `g4-citations` |
| G5 combined gate (2026-12-20) | Score threshold, sufficient-context judge, or both, against the LLM's own `[NO_ANSWER]` | Dev + 47 leave-relevant-out (synthetic) negatives: score gates refuse 8–14/45 sufficient contexts against 0/45; judge with adaptive thinking 47/52 insufficient, LLM OR judge 50/52, LLM 27/52, all 0/45 sufficient (Holm p 0.0023, < 0.0001); `nodiac` agrees. Real insufficient: judge 2/5, LLM 3/5 | No threshold, keep `[NO_ANSWER]`; the adaptive judge is the candidate once the members' labels exist (kappa rule) | `g5-combined-gate` |
| G0 (2026-12-20) | Can an LLM judge the answers? Preparation | 60 dev answers from 14 pinned runs (seed 0), a 4-label guideline, blind sheets M1–M3, kappa CLI; Haiku judge 60/60 valid replies; Sonnet not run (≈ 0.66 USD) | No result before the members' sheets (kappa ≥ 0.6 on ≥ 50) | `g0-judge` |
| G6 (2026-12-20) | Safety Gate: rules against LLM-written warnings | Rules alone (n 70, draft labels): emergency recall 7/10, false alarms 1/47. Warning on the first line, recall / false: LLM-written 5/7 and 19/43 on dev, 13/16 and 0/4 on 20 draft scenarios; rules + plain answer 2/7 and 0/43, 13/16 and 1/4 | Pending the members' approval of the draft labels | `g6-safety` |
| G7 (2026-12-22) | Guided steps as one JSON answer (cited answer, cited steps, technician flag, one thing to ask), and the whole agent on the first turn | 50 dev queries, prompt tuned on them: 1 refusal (the electric shock), 0 refusals with a grade-2 section, 200 cited steps, 1 uncited dropped, 0 texts in the wrong language, p95 3.2 s for the call. Agent: 44 steps, 5 questions, 1 block; p95 6.9 s per turn on an Apple M4 | Used by the app (`AGENT_PROVIDER=rag`); quality pending the members' sheets | `g7-steps` |
| G8 (2026-12-22) | One prompt rule: a code that the user did not report may only be a condition | 10 brand messages x 4: answers that state an unreported code 7 of 40 → 3 and 1 of 40; "tủ lạnh lg không lạnh" 4 of 4 → 0 of 8. 50 dev queries, 3 runs each: refusals, steps and gate stops inside the same range | Used by the app; the messages were written after the fault was seen | `g8-unreported-codes` |
| A4 (2026-12-22) | What the search and the prompt see from the second message on: all messages joined (the app before), the last one, rules, or one short Haiku call that keeps case notes | 267 simulated conversations, design and rule fixed on the tune half, held half run once (141): nDCG@10 0.620 → 0.752 (+0.132 [+0.078, +0.188], Holm p 0.0006; ceiling 0.777); replies that need a new answer right 56 → 72 of 77; corrected brand 12 → 24 of 24. +0.4 s per turn at p50 | Used by the app, except answers to "which appliance?" (−0.052, over the limit of the rule) | `a4-multi-turn-context` |

## OCR (not in `eval/results/`)

| ID | Question | Result | Where |
|---|---|---|---|
| OCR comparison | PaddleOCR or EasyOCR on 15 CC images | PaddleOCR 25/31 strings strictly (PR says 26), 11/15 images; EasyOCR 11–12/31, 4/15. Misreads keep confidence 0.84–0.96 | PR #43 (Nhân) |
| OCR Tier 1 smoke | 15 Tier 1 CC images, labels read by Claude, not checked by a member | Printed text and model plates 27/28; large LCD / 7-segment digits 3/7; the one real error code ("Err") missed, read after crop and 3× zoom | Status report, 2026-12-18 |

## On hold or not run

- F1 (fine-tune a reranker with Claude as teacher): stopped. The `reasoning_extraction` safeguard refused 11 times. Possible only with a non-Claude teacher (bge) and queries not written by Claude.
- K6c (Gemini as reranker, a check on the Claude-labels circularity): dropped by the team (2026-12-18). The reranker stays Haiku; the test set (members' labels) is the check.
- Q6 query expansion (AMA-168): to do.
- Multi-turn follow-up queries (slots carried over, rewrite): not designed as an experiment yet.
- Test set (100 queries, members only), blind check of `q-dev-001`–`q-dev-010`, members' judgments of G1/O1: pending.
