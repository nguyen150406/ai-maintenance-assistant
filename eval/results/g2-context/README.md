# G2: how the context of the answer is built (AMA-140, AMA-141)

- Question: does the answer change, and does the prompt get cheaper, when the context holds the matched chunk of each section instead of the whole section (AMA-140), or the same sections in document order instead of best first (AMA-141)?
- Baseline: the setting G1 proposes (`../g1-answers/README.md`): run of `k6-haiku-n20` (current-best), top 5 sections, Claude Haiku 5.5, prompt `vi`, effort low, thinking off. Dev, 50 queries. Its row here is a cache replay of `../k6-llm-rerank/k6-haiku-n20.claude-haiku-5-5.vi-k5-low-nothink.gen.dev.json`: 50 of 50 answers identical.
- Variants, new options of `pipeline generate` (`data/pipeline/passages.py`):
  - `--context chunks`: the matched chunk of each section. `--context chunks+neighbours`: that chunk and the one before and after it in the same section (fewer at a section edge).
  - `--order document`: the sections grouped by source document (documents in the order of their best section), then by position in the document.
- **Which chunk matched is recomputed.** A run file keeps section ids and one score per section, not the chunk. The matched chunk is the best BM25 chunk of the section for the query (the index's analyzer). It is not necessarily the chunk that the dense or the rerank stage scored.
- A full section is cut at 2,000 characters, as in G1. The chunk modes are not cut: their window bounds them.
- Index `kb-2026-12-10-53593f`: 1,349 chunks in 1,070 sections (`table_rows` chunking).
- Reports, written by committed commands (see Reproduce): `contexts-dev.md` (every number below) and `../g1-noise/noise-dev.md` (four runs of the baseline setting; card `../g1-noise/README.md`).
- Answer quality is not measured here. It is a member judgment: one sheet per setting in `eval/cache/answers/g2-context/*.sheet.tsv`, in the G1 sheet format.

## Result (dev, n = 50, one run per setting)

| Context | Order | Prompt tokens mean | p95 | Input vs baseline | Abstains on | Contexts that differ | Answers that differ | Jaccard of those, mean (min) | Answer chars mean |
|---|---|---|---|---|---|---|---|---|---|
| full (baseline) | best | 2,527 | 4,042 | – | 018, 020, 031 | – | – | – | 1,166 |
| chunks | best | 2,237 | 3,103 | −11.5% | 018, 031 | 17 | 17 | 0.43 (0.28) | 1,178 |
| chunks+neighbours | best | 2,498 | 3,967 | −1.1% | 018, 020, 031 | 10 | 10 | 0.42 (0.12) | 1,179 |
| full | document | 2,527 | 4,042 | 0% | 018, 028, 031, 032, 047 | 34 | 34 | 0.49 (0.28) | 1,194 |
| chunks+neighbours | document | 2,498 | 3,967 | −1.1% | 018, 020, 028, 031, 032, 047 | 38 | 38 | 0.48 (0.12) | 1,193 |

- The variants ran through the cache: a query whose context equals the baseline's replays the baseline's answer. So an answer differs only where the context differs, and it differs everywhere the context differs (the two sets of queries are equal for every variant). `contexts-dev.md` lists those queries per variant: they are the rows of a sheet that carry information.
- Jaccard: overlap of the word sets of the variant's and the baseline's answer (lower-cased, split on white space).
- Input cost follows the prompt tokens. At 0.10 USD per million input tokens the baseline context costs 0.00025 USD per query; `chunks` saves 0.00003 USD per query.
- Output: 34,805 to 35,725 completion tokens per setting (baseline 34,969). All answers ended normally (`end_turn`), no invalid citation.
- Why `chunks+neighbours` saves so little: 27 of the 250 context slots are sections with more than one chunk.
- Grade-2 text: 45 of the 50 contexts hold a grade-2 section, the same sections in every variant. The matched chunk of a section is always kept. Grade-2 sections that lost other chunks: 16 with `chunks`, 7 with `chunks+neighbours`. Whether a dropped chunk held the answer is not measured.

## Abstentions against the spread of the baseline setting

One run cannot show an effect on abstentions: the baseline setting, run 4 times on the same prompts, abstains on 3, 5, 3 and 5 queries, on 7 different queries in all, and two of its runs differ by 2 or 4 decisions (`../g1-noise/README.md`). The number after each query is in how many of those 4 runs the baseline abstained on it.

| Context | Order | Abstains on (baseline runs that abstain, of 4) | In no baseline run |
|---|---|---|---|
| full, 4 runs | best | 031 (4), 018 (3), 020 (3), 047 (3), 017 (1), 032 (1), 045 (1) | – |
| chunks | best | 018 (3), 031 (4) | none |
| chunks+neighbours | best | 018 (3), 020 (3), 031 (4) | none |
| full | document | 018 (3), 028 (0), 031 (4), 032 (1), 047 (3) | 028 |
| chunks+neighbours | document | 018 (3), 020 (3), 028 (0), 031 (4), 032 (1), 047 (3) | 028 |

- **No variant leaves the spread of the baseline, except for one decision: document order abstains on 028, which no baseline run did.** That is one answer: 028 is not among the 10 queries whose `chunks+neighbours` context differs from the full one, so the combined variant replays it.
- For scale: two of the four baseline runs each have abstentions that no other baseline run shows (run 2: 017 and 045; run 4: 032). One such query in a variant is what a rerun of the baseline gives.
- No variant answers a query on which all 4 baseline runs abstain (only 031 is such a query).
- The same holds for the answers. A variant's answer on a changed context overlaps the baseline's by 0.42 to 0.49 (mean over the 10 to 38 changed queries); two runs of the baseline on the same context overlap by 0.47 to 0.50 (mean over all 50 queries).

## The 2,000-character cut of the baseline

16 of the 250 slots are sections longer than 2,000 characters, so the baseline shows only their beginning (table in `contexts-dev.md`).

- In 9 of them the matched chunk lies wholly before the cut.
- In 4 the cut goes through the matched chunk; all 4 are grade-2 sections. The baseline shows 858 of 961 characters (010), 69 of 1,007 and 855 of 1,158 (two sections of 017), 16 of 1,033 (024).
- In 3 the matched chunk starts after the cut and the baseline shows none of it (018, 022, 041; sections of grade 0, 1 and 0).
- The chunk modes show these chunks whole. So on these slots a chunk mode differs from the baseline in two ways at once: less of the section, and a part the baseline cut off.

## Conclusion

- **Cost (automatic):** `chunks` uses 11.5% fewer input tokens, `chunks+neighbours` 1.1% fewer, document order the same. In money the largest saving is 0.00003 USD per query.
- **Abstentions and answer changes (automatic):** no difference from the baseline can be claimed for any variant. All of them stay within what four runs of the baseline itself show, apart from one abstention (028, document order) on one run.
- **Which answers are better: pending the members' sheets.**
- Proposed decision: none before the sheets. Nothing measured here is a reason to change the context of the app's answer call.

## Limits

- One run per variant against 4 runs of the baseline. A variant's own spread is not measured, so "within the baseline's spread" is the most this run can say.
- A member who compares a variant's sheet with the baseline's sheet sees the run-to-run differences as well. The live sheets in `eval/cache/answers/g1-noise/` show how large those are.
- n = 50, dev only. No bootstrap CI: the measures are token sums and sets of queries, not a per-query score.
- The matched chunk is a BM25 recomputation (see above), and the chunk modes are not cut at 2,000 characters.
- If the team wants the abstention question settled: 3 live runs of `chunks` and of document order are 300 calls, about 0.18 USD.

## Cost

- Variants: 67 calls, 173,230 tokens in, 50,663 out, 0.043 USD (`usage.jsonl`, by the cache keys of the requests the baseline did not make). The other 133 requests of the four variants were cache hits.
- Baseline reruns: 150 live calls, 0.090 USD (`../g1-noise/README.md`).

## Reproduce

```bash
cd data
G="uv run --extra llm python -m pipeline generate --experiment g2-context --system k6-haiku-n20 --model claude-haiku-5-5 --prompt vi -k 5 --effort low --thinking disabled"
${=G}                                                  # baseline, replayed from the cache
${=G} --context chunks
${=G} --context chunks+neighbours
${=G} --order document
${=G} --context chunks+neighbours --order document
T=k6-haiku-n20.claude-haiku-5-5.vi-k5-low-nothink
uv run python -m pipeline contexts --experiment g2-context \
  --tags $T $T-chunks $T-chunks+neighbours $T-docorder $T-chunks+neighbours-docorder \
  --runs k6-llm-rerank/$T g1-noise/live-1/$T g1-noise/live-2/$T g1-noise/live-3/$T
```

`k6-haiku-n20.dev.json` and `runs/` are copies from `../k6-llm-rerank/`: `generate` reads the run from its own experiment folder.
