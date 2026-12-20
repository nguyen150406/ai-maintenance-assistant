# q1-slots (Q1 slot filters from rules, AMA-84; S1 official sources only, AMA-94; RQ2, RQ7)

- Questions: (Q1) does filtering the sections by the device, brand, model and error code the query states rank better, and do simple rules find those slots as well as the gold annotation? (S1, RQ7) is a corpus of official sources only (support articles and manuals) enough?
- Baseline: `k5-cascade-bge-n20` (`current-best`), no filter. Holm across the three systems below.
  - `q1-gold-slots`: the query's gold slots as filters (`filters: slots`, the RQ2 upper bound).
  - `q1-rules`: filters from rules (`filters: detected`, new): the device from a few words per category matched without diacritics (`CATEGORY_WORDS` in `pipeline/detect.py`), the brand, model and error code from `detect()` (R6). A slot is set only when exactly one value is found. The filter keeps sections whose source covers all brands (B5).
  - `s1-official`: `filters: official`.
- Rules against gold on dev: device 47 right of 48, brand 21 of 21, error code 7 of 9, no wrong value. Caveat: the device words were written while looking at the dev queries; they are generic device names, but the test set has to confirm.
- Pooling: with `c1-chunking` (216 new pairs); judged@10 = 1.000. Qrels `259ea690`.

## Result (dev, 50 queries, qrels 259ea690)

| System | nDCG@10 | Δ | 95% CI | p (Holm) | W/T/L | MDE |
|---|---|---|---|---|---|---|
| `k5-cascade-bge-n20` | 0.634 | | | | | |
| `q1-gold-slots` | 0.681 | +0.048 | [+0.013, +0.090] | 0.012 | 13/33/4 | 0.056 |
| `q1-rules` | 0.681 | +0.048 | [+0.013, +0.090] | 0.012 | 13/33/4 | 0.056 |
| `s1-official` | 0.294 | −0.340 | [−0.430, −0.247] | 0.0003 | 7/1/42 | 0.135 |

By language (descriptive): `en` (8) +0.206, `vi-` (13) +0.047, `vi+` (29) +0.004 for both filters.

- **Decision: `current-best` becomes `q1-rules`.** It passes the rule (Holm p 0.012, CI excludes 0); the rules give the same ranking as the gold slots on every dev query. Latency: the rules are a regex pass over the query and the filter only shortens the candidate lists, so the p95 of `k5-cascade-bge-n20` (1.58 s on the M4 GPU) is an upper bound; not timed separately.
- The filter removes sections about another device or brand from the candidates; the largest gain is on the 8 English queries (not tested per stratum).
- Risk: a wrong slot removes every relevant section. On dev no slot was wrong; on the test set, count wrong slots before trusting the gain.
- S1: official sources alone lose most queries; the community and retailer sources and the team's repair cards are needed (RQ7).

```bash
cd data
uv run python -m pipeline eval --experiment q1-slots --version kb-2026-12-10-53593f --system ../eval/systems/k5-cascade-bge-n20.yaml \
    ../eval/systems/q1-gold-slots.yaml ../eval/systems/q1-rules.yaml ../eval/systems/s1-official.yaml
uv run python -m pipeline compare --experiment q1-slots --baseline k5-cascade-bge-n20 --by language
```
