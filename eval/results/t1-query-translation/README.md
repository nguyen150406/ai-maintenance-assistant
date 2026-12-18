# t1-query-translation (T1, the query in the other language; RQ1)

- Question: the error analysis puts cross-language mismatch among the main failure causes. Does searching the query a second time in the other language, and fusing that ranking in, bring the other language's sections into the top 10?
- Baseline: `k3-minilm-n50-bigram` (`current-best`).
- Candidates (Holm across the two):
  - `t1-qtr-en-minilm-n50-bigram`: only English queries get a Vietnamese translation. The KB is mostly Vietnamese.
  - `t1-qtr-both-minilm-n50-bigram`: every query gets a translation (vi → en and en → vi).
- How: `query: {translate: ...}` in the system file (new in `pipeline/evaluate.py`). The query language is read from the text (Vietnamese if it has diacritics or passes the no-diacritics test, else English); the restored query is the one translated; the translation's BM25 and dense rankings join the RRF. The reranker still reads the query as typed (restored), since mMiniLM is multilingual.
- Translator: `VietAI/envit5-translation`, the C3 model, greedy, cached in `eval/cache/seq2seq`. C3 already found its vi → en output degenerate (repeated phrases), which is the risk of the `both` candidate.
- Fixed: index `kb-2026-12-10-53593f`, dev split; also the `xl` and `nodiac` variants (descriptive).
- Pooling: the top 10 of the six dev and `xl` runs were pooled; 145 new pairs, labelled by Claude with the dev rules (129 grade 0, 12 grade 1, 4 grade 2). judged@10 = 1.000 for every dev and `xl` run; `t1-qtr-both` on `nodiac` is 0.94 (not pooled; a lower bound).
- Decision rule: Holm p < 0.05, CI excludes 0, within the latency budget; else `current-best` stays.
- This card was written after the run (same day); the question and the rule are those of C3 and K4.

## Result (dev, 50 queries, harness and qrels in each `*.dev.json`, qrels 9e90df70)

| System | nDCG@10 | Δ | 95% CI | p (Holm) | W/T/L | MDE | `xl_recall@10` | `xl_recall@50` | recall@50 |
|---|---|---|---|---|---|---|---|---|---|
| `k3-minilm-n50-bigram` | 0.551 | | | | | | 0.041 | 0.071 | 0.666 |
| `t1-qtr-en-minilm-n50-bigram` | 0.574 | +0.022 | [−0.015, +0.072] | 0.813 | 4/41/5 | 0.064 | 0.115 | 0.176 | 0.717 |
| `t1-qtr-both-minilm-n50-bigram` | 0.530 | −0.021 | [−0.073, +0.037] | 0.813 | 11/13/26 | 0.080 | 0.192 | 0.509 | 0.715 |

By language (descriptive): English queries (n = 8) +0.144 with either candidate; `vi+` (29) 0.000 and −0.027; `vi-` (13) −0.003 and −0.110.

Variants (descriptive): `xl` +0.055 [−0.013, +0.122] (`en`) and +0.042 (`both`), Holm p 0.23 and 0.25; `nodiac` 0.000 (`en`, no English query) and −0.029 (`both`).

- **Decision: `current-best` stays.** Neither candidate passes the rule.
- The English-only translation helps exactly where it acts: the 8 English queries gain on average, and the Vietnamese ones barely move (one of them, `reset tivi samsung`, is read as English and translated). With n = 8 that is not testable here; it is the candidate to re-check on the test set's English queries, or to take into the app as a cheap option (one translation call only for English queries).
- Translating every query hurts the Vietnamese ones although it finds many more English sections at depth 50 (`xl_recall@50` 0.07 → 0.51): the vi → en translations add noise rankings, and the reranker's top 50 then holds fewer of the right Vietnamese sections. This matches C3's finding on this model's vi → en output.
- Latency: not measured. The `en` candidate adds one T5-base translation, and the first stage a second time, for English queries only (8 of 50 on dev); time it with `--latency` before any adoption.

```bash
cd data
uv run python -m pipeline eval --experiment t1-query-translation --version kb-2026-12-10-53593f \
    --system ../eval/systems/k3-minilm-n50-bigram.yaml ../eval/systems/t1-qtr-en-minilm-n50-bigram.yaml \
    ../eval/systems/t1-qtr-both-minilm-n50-bigram.yaml            # also --variant xl, --variant nodiac
uv run python -m pipeline compare --experiment t1-query-translation --baseline k3-minilm-n50-bigram --by language
```
