# q1-llm-slots (Q1 with an LLM slot extractor, AMA-131; RQ2)

Status: done. Measured on dev, `nodiac` and `xl`; decision: the rule slots stay. The ablation of current-best (AMA-137) is in `eval/results/q5-ablation/`.

- Question: do slots from one Claude Haiku 5.5 call (category, brand, error code, model) rank better as filters than the rule slots of `q1-rules` (`pipeline/detect.py`)?
- Extractor: `pipeline/slots_llm.py`. One call per query (effort low, thinking off, `max_tokens` 200), the closed vocabularies of the index (14 categories, 13 brands, 94 error codes, 4 models) in the prompt, JSON reply. `validate` keeps only vocabulary values; a code or model is kept only when it names one entry for the stated brand and category.
- Systems, all on the stage before the Haiku reranker (no reranker call): baseline `g5-minilm-stage` (`filters: detected`, the rule slots), `q1-llm` (`filters: llm`), `q1-llm-fallback` (`filters: llm-fallback`: the rules, the LLM only when the rules find no slot). Index `kb-2026-12-10-53593f`. The baseline run reproduces the earlier one in `eval/results/g5-score-signal/` (same config hash `9d098d99`, qrels `d92a3874`, dev nDCG@10 0.5991 on 50 queries).

## Slots against gold (hit/predicted; gold count in the header)

| Set (n) | Extractor | category | brand | model | error code |
|---|---|---|---|---|---|
| dev (50), gold 48/21/3/9 | rules | 47/47 | 21/21 | 3/3 | 7/7 |
| | LLM | 48/48 | 21/21 | 2/2 | 9/9 |
| nodiac (29), gold 28/12/2/6 | rules | 27/27 | 12/12 | 2/2 | 5/5 |
| | LLM | 28/28 | 12/12 | 2/2 | 6/6 |
| xl (50), gold 48/21/3/9 | rules | 44/44 | 21/21 | 3/3 | 7/7 |
| | LLM | 48/48 | 21/21 | 2/2 | 8/8 |

Precision is 1.00 for both extractors on every slot and set (no predicted value differs from gold). Recall = hit / gold: on dev the rules reach 47/48, 21/21, 3/3, 7/9 and the LLM 48/48, 21/21, 2/3, 9/9.

Queries where the two differ (dev): `q-dev-002` ("may giat lg bao OE": the LLM returns 0E, the rules no code), `q-dev-007` (the LLM maps the described blink pattern to `RED-BLINK-2`), `q-dev-015` (the LLM adds the category), `q-dev-016` (the query has the partial model code `UA55KU6400`; the rules match it by prefix, the LLM returns null). `nodiac`: `q-dev-007`, `q-dev-015`. `xl`: `q-dev-002`, `-003`, `-004`, `-014`, `-015` (LLM adds a slot), `-016` (LLM misses the model). Per query: `slots/accuracy.json`.

## Retrieval (nDCG@10, paired against `g5-minilm-stage`, qrels of dev)

| Set (n) | System | nDCG@10 | Δ | 95% CI | p (Holm) | W/T/L |
|---|---|---|---|---|---|---|
| dev (50) | `g5-minilm-stage` | 0.5991 | | | | |
| | `q1-llm` | 0.5991 | 0.0000 | [0.0000, 0.0000] | 1.00 | 0/50/0 |
| | `q1-llm-fallback` | 0.5991 | 0.0000 | [0.0000, 0.0000] | 1.00 | 0/50/0 |
| nodiac (29) | `g5-minilm-stage` | 0.5774 | | | | |
| | `q1-llm` | 0.5774 | 0.0000 | [0.0000, 0.0000] | 1.00 | 0/29/0 |
| | `q1-llm-fallback` | 0.5774 | 0.0000 | [0.0000, 0.0000] | 1.00 | 0/29/0 |
| xl (50) | `g5-minilm-stage` | 0.5503 | | | | |
| | `q1-llm` | 0.5557 | +0.0054 | [0.0000, +0.0163] | 1.00 | 1/49/0 |
| | `q1-llm-fallback` | 0.5503 | 0.0000 | [0.0000, 0.0000] | 1.00 | 0/50/0 |

- **No significant difference on any set; by the project's rule the rule slots stay.** The LLM slots change the nDCG@10 of 1 query instance out of 129 (`q-dev-014` on `xl`: the rules give brand and model, the LLM adds the category `washer`; it is the only query whose nDCG@10 differs, listed per set under `retrieval_changed` in `slots/accuracy.json`).
- Why the extra slots do not move the ranking: `lexical.allowed` uses an error code only for the brand and category it implies, so a code added to a query that already has both (`q-dev-002`, `q-dev-007`) filters nothing more, and a category added next to a code (`q-dev-015`) is already implied. The missing model of `q-dev-016` did not change its score.
- Wrong filters: the LLM produced no value that differs from gold on the 129 query instances, so the count of queries where a wrong LLM slot removed every grade-2 section is 0.
- Cost of the extra call: 1,127 prompt and 38 completion tokens per query on average (129 live calls on dev, `nodiac` and `xl`; 145,356 and 4,932 tokens, summed from the client's log `eval/cache/llm/usage.jsonl` by cache key: `calls` in `slots/accuracy.json`). At the Haiku 5.5 rate of 0.10 / 0.50 USD per million input / output tokens that is 0.00013 USD per query and 0.017 USD for the 129 calls.
- Latency of the extra call: median 895 ms, p95 1,116 ms, max 2,048 ms (129 live calls, sequential, shared laptop and network: not official). It would run before retrieval, so it adds to the p95 of the pipeline.

## Limits

- The prompt names the letter-O-for-0 misreading, which is known from `q-dev-002`; and the validator was fixed after the first dev run (it stripped the hyphens of `RED-BLINK-2`; the prompt was not changed). Both are tuned on dev: the test set has to confirm the slot recall.
- With 3 models and 9 codes in the gold slots, the per-slot counts are small.

## Commands

The LLM calls are cached by content, so a rerun reads them from `eval/cache/llm` and reports the same numbers.

```bash
cd data
S="../eval/systems/g5-minilm-stage.yaml ../eval/systems/q1-llm.yaml ../eval/systems/q1-llm-fallback.yaml"
uv run --extra llm python -m pipeline eval --experiment q1-llm-slots --version kb-2026-12-10-53593f --system ${=S}   # also --variant nodiac / xl
uv run python -m pipeline compare --experiment q1-llm-slots --baseline g5-minilm-stage   # also --variant nodiac / xl
uv run --extra llm python -m pipeline.slots_llm   # slots/accuracy.json (reads the run records above for retrieval_changed)
```
