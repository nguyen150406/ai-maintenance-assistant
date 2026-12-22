# A4: the context of a later message (search and answer)

**Decision: pending, the held half has not been run.** The design and the rule below were fixed before it.

## Question

From the second message on, what should the search and the answer prompt be made of? Before A4 the app joined all the
messages of a problem into one text. A real chat (2026-12-22) showed the cost: "tủ lạnh của tôi là LG" led to an
answer about an error code that nobody had mentioned.

## Setup

- Data: `data/benchmark/conversations/dev.jsonl`, 267 conversations over the dev queries that have a grade-2 section.
  A conversation is a frozen session (first message, AMA's real reply, the step shown) plus one new message.
  Tune = odd query numbers (126 conversations, 23 queries), held = even ones (141).

| Kind | The new message | tune / held | Written by |
|---|---|---|---|
| `device` | answers "which appliance?" | 22 / 23 | simulated users of A1 |
| `brand` | adds the brand | 8 / 10 | Haiku 5.5 |
| `correct` | takes back a wrong brand | 16 / 24 | Haiku 5.5 |
| `aside` | small talk, not done yet | 22 / 22 | Haiku 5.5 |
| `step` | asks about the step shown | 21 / 22 | Haiku 5.5 |
| `new` | starts another problem (a dev query) | 20 / 20 | dev queries as typed |
| `stuck` | did every step, wants more | 17 / 20 | Haiku 5.5 |

- Code: `data/pipeline/context.py` (prompts, checks), `backend/scripts/multi_turn.py` (this experiment), the app's own
  retriever (`k6-haiku-n20`), agent and Safety Gate. Answers: Haiku 5.5, effort low, thinking off.
- Search arms: `concat` (the app before A4), `last` (only the new message), `rules` (vocabulary and patterns, no LLM),
  `notes` (one short Haiku call restates the problem), `gold` (the original query with the right slots: the ceiling).
- Answer arms: a query from above with the single-turn prompt (`question`), the whole transcript, or labelled case notes
  for a question about a step and for "what is left" (`fields`).
- App: `RagAgent.handle_turn` on the same sessions with the notes switched off (before) and on (after).
- Labels: dev qrels (Claude labels). Everything here is a rule or a count; no LLM judged an answer.
- Statistics: conversations of one query are not independent, so the bootstrap resamples queries (10,000) and the
  randomization test flips signs per query; Holm over the arms of a table.

## Decision rule (fixed before the held half)

Take `notes` into the app when, on the held half:

1. pooled nDCG@10 (all kinds but `step`) is higher than `concat` with Holm p < 0.05, and no kind loses more than 0.05;
2. the app is right more often after than before, pooled, and not less often on any kind by more than 2 conversations.

If `rules` comes within 0.02 of `notes`, the LLM call has to earn its place on `step` and `stuck`; otherwise `rules`
is taken, since it is free.
