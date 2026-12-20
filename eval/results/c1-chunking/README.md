# c1-chunking (C1 chunk size, C2 chunk prefix; AMA-69, RQ4)

- Question: with the retrieval system fixed, does another chunking of the same sections, or another text in front of each chunk, rank the sections better?
- Baseline: `k5-cascade-bge-n20` (`current-best`) on the frozen index `kb-2026-12-10-53593f`: `table_rows` chunks up to 1,200 characters, each starting with its heading path.
- Candidates (Holm across the six), each `current-best` unchanged on an eval-only index built from the same 1,070 sections (`kb-2026-12-10-53593f+<name>`; rebuilding with the baseline config gives the frozen chunks hash `51ccfe59` again, so only the chunking differs):
  - C1 `c1-fixed200`: 200-word windows, 40-word overlap (1,284 chunks);
  - C1 `c1-section`: one chunk per section (1,070);
  - C1 `c1-rows600`: `table_rows` up to 600 characters (1,721);
  - C2 `c2-noprefix`: no heading path in front (1,349);
  - C2 `c2-meta`: a line with the device names in both languages and the brand (from `vocab/`) before the heading path (new `chunking.prefix: meta`);
  - C2 `c2-ctx`: one sentence written by Claude Haiku 5.5 that places the chunk in its document, before the chunk (Anthropic's contextual retrieval; new `chunking.context`; 1,349 calls, thinking off, about 0.55 USD).
- Sections are what is judged, so the qrels apply to every chunking. The rerankers read the chunks that won the first stage, cut at 256 tokens.
- Pooling: the top 10 of every run here and in `q1-slots` (dev); 216 new pairs labelled by Claude (10 grade 2, 29 grade 1, 177 grade 0). judged@10 = 1.000 for every run. Qrels `259ea690` (4,888 pairs); the baseline is 0.634 on them (0.643 on the K5 qrels).

## Result (dev, 50 queries, qrels 259ea690)

| System | nDCG@10 | Δ | 95% CI | p (Holm) | W/T/L | MDE |
|---|---|---|---|---|---|---|
| `k5-cascade-bge-n20` | 0.634 | | | | | |
| `c1-fixed200` | 0.641 | +0.008 | [−0.003, +0.020] | 0.83 | 10/35/5 | 0.017 |
| `c1-section` | 0.634 | +0.001 | [−0.006, +0.007] | 1.00 | 9/32/9 | 0.009 |
| `c1-rows600` | 0.620 | −0.014 | [−0.047, +0.009] | 1.00 | 16/21/13 | 0.042 |
| `c2-noprefix` | 0.476 | −0.157 | [−0.211, −0.107] | 0.0006 | 5/4/41 | 0.075 |
| `c2-meta` | 0.647 | +0.013 | [−0.003, +0.029] | 0.67 | 22/15/13 | 0.024 |
| `c2-ctx` | 0.626 | −0.008 | [−0.052, +0.032] | 1.00 | 19/8/23 | 0.061 |

By language (descriptive): `en` (8) gains with `fixed200` (+0.052) and `meta` (+0.032); `vi-` (13) loses with `rows600` (−0.051) and `ctx` (−0.034).

- **Decision: the chunking stays.** No candidate gains significantly. Chunk size hardly matters once two rerankers reorder the sections: most sections are one chunk anyway (1,349 chunks for 1,070 sections).
- **The heading path is essential**: without it the system loses 0.157 (41 of 50 queries worse). A one-row chunk without its heading does not say which device or problem it is about.
- The device-name line (`meta`) is the best candidate, small and not significant; it is cheap and helps the English queries, worth re-checking on the test set. The LLM context sentence does not help here; likely reasons (not tested): the heading path already carries most of the context it adds, and the sentence moves the chunk's own text toward the rerankers' 256-token cut.

```bash
cd data
# index variants: pipeline.build.build(config, version="kb-2026-12-10-53593f+<name>") with the frozen config plus
#   chunking: {strategy: fixed | section} / {max_chars: 600} / {prefix: none | meta} / {context: {model: claude-haiku-5-5, thinking: disabled}}
uv run python -m pipeline eval --experiment c1-chunking --version "kb-2026-12-10-53593f+c2-meta" --system ../eval/systems/c2-meta.yaml
uv run python -m pipeline compare --experiment c1-chunking --baseline k5-cascade-bge-n20 --by language
```
