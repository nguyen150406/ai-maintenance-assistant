# G7: guided steps as JSON, and the whole agent on the dev queries (2026-12-21/22)

- Question: can one LLM call return what the guided chat needs (a cited answer, cited steps, a technician flag, one
  thing to ask for), without the faults read in the answers of G4 `vi-cite`?
- Why not `vi-cite`: read one by one by Claude (not a member's judgment), 30 of its 50 answers were usable, 14 needed
  a fix, 5 failed and 1 refused with reason. The faults: safety warnings deleted by the repair round, refusals with a good
  passage in the context, the wrong language, and technician work given to the user.
- New in `data/pipeline/steps.py`: an English system prompt that asks for one JSON object
  `{answerable, ask, answer, answer_sources, steps[{text, sources, technician, power_off}]}`; `parse()` drops every step without
  a valid source; no repair round. The language is decided by rule and repeated at the end of the user message. Warnings are not
  written by the LLM: the Safety Gate adds them (safety-policy.md §6).
- Setup: 50 dev queries, context = top 5 sections of `k6-haiku-n20` (run in `../k6-llm-rerank/`), Claude Haiku 5.5,
  effort low, thinking off. Grades: `data/benchmark/retrieval/qrels/dev.qrels` (Claude's labels).

```bash
cd data && uv run python -m pipeline.steps                                # k6-haiku-n20.claude-haiku-5-5.dev.json
cd backend && uv run --extra rag python scripts/agent_dev.py              # agent.dev.json
```

The prompt was changed twice while reading the dev answers, so these numbers describe dev and are not an estimate for new
queries. No quality is claimed: that needs the members' sheets.

## Generation alone

| Measure | Value |
|---|---|
| Refused | 1 of 50 (`q-dev-031`, an electric shock; the app blocks it before the LLM) |
| Refused with a grade-2 section in the context | 0 |
| Answered with only grade-0 sections in the context | 2 (`q-dev-018`, `q-dev-020`) |
| Steps | 200 kept, 1 dropped because it named no source |
| Steps flagged for a technician | 34; the app never shows their text |
| Steps the rules stop although the LLM did not flag them | 0 |
| Texts in another language than the query | 0 |
| Cited sections (distinct per query) | 168: 125 of grade 2, 8 of grade 0 |
| Time | p50 2.6 s, p95 3.2 s |
| Tokens | 141,112 in, 25,061 out |

## The whole agent, first turn (`agent.dev.json`)

| Reply | Queries |
|---|---|
| A step, with the answer and its sources above it | 44 |
| A question: device (`019`, `020`), brand (`025`, `026`), model (`047`) | 5 |
| Blocked by the Safety Gate, no LLM call | 1 |

Time of the 46 turns that call the LLM, on an Apple M4: p50 5.8 s, p95 6.9 s, longest 7.3 s; the target is p95 ≤ 10 s
(NFR). Loading the models takes 9.5 s once. No reply was degraded. A run one day earlier gave 44 steps, 4 questions, 1 block and 1
hand-over to a technician (`q-dev-033`), p95 7.5 s.

## Limits

- One run per setting. A rerun changes some texts (see `../g1-noise/`).
- Counts only: whether a sentence is faithful to its source is not measured here.
- Only the first turn is run on all queries. Later turns were tried by hand and by `backend/app/tests/test_rag_agent.py`.
- `q-dev-026` names a brand (Toshiba) that the catalogue does not have, and is still asked for the brand; the choices now
  include "another brand".
