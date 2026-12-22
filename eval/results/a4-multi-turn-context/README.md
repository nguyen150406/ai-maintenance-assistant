# A4: the context of a later message (search and answer)

**Decision: take the case notes (`notes` + `fields`) into the app.** On the held half the search improves from 0.620 to
0.752 nDCG@10 (+0.132 [+0.078, +0.188], Holm p 0.0006), and of the 77 messages that need a new answer the app gets 72
right instead of 56 (+20.8 points [+12.5, +28.6], p 0.0013). One clause of the rule failed for one kind (`device`,
−0.052 against the limit of −0.05), so that kind keeps the old way.

The design and the rule below were committed (5b1e4fc) before the held half was run, once.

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

## Results

Generated tables: `report.tune.md`, `report.held.md`. Rows: `arms.*.jsonl`, `app.*.jsonl` (ids and counts; the texts
repeat KB content and stay in the git-ignored cache).

### Search, nDCG@10 pooled over all kinds but `step`

| Query | tune (105) | held (119) | Δ held vs `concat` | Grade 2 in the top 5, held | Slots right, held |
|---|---|---|---|---|---|
| `concat` (before) | 0.661 | 0.620 | | 84.9% | 76.5% |
| `last` | 0.422 | 0.429 | −0.192 [−0.260, −0.120], p 0.0006 | 65.5% | 73.9% |
| `rules` | 0.725 | 0.728 | +0.108 [+0.067, +0.149], p 0.0006 | 89.9% | 90.8% |
| **`notes`** | 0.760 | **0.752** | **+0.132 [+0.078, +0.188], p 0.0006** | 93.3% | 91.6% |
| `gold` (ceiling) | 0.758 | 0.777 | +0.157 [+0.101, +0.218], p 0.0004 | 95.0% | 100% |

By kind, held, `concat` → `notes`: `correct` 0.413 → 0.789, `stuck` 0.602 → 0.740, `new` 0.649 → 0.773, `brand` 0.739 →
0.826, `aside` 0.613 → 0.694, `device` 0.783 → 0.731.

### The app, before and after (held, 141 conversations)

| Kind | n | Right before | Right after |
|---|---|---|---|
| `device` | 23 | 21 | 20 |
| `brand` | 10 | 9 | 10 |
| `correct` | 24 | 12 | 24 |
| `new` | 20 | 14 | 18 |
| **These four: a new answer is needed** | **77** | **56 (73%)** | **72 (94%)** |
| `stuck` | 20 | 10 | 17 |
| `step` | 22 | 0 | 21 |
| `aside` | 22 | 0 | 21 |

Over all 141: 66 → 131 (47% → 93%). **Do not quote this pair alone**: for `step` and `aside`, right means that the user
keeps their place in the plan, which the old app had no way to do, so its 0 is by definition. The four kinds above are
the fair comparison.

- Old brand or appliance still in the answer: 3 → 0 of 141 replies.
- `stuck`: the prompt with labelled notes repeats a done step in 3 of 20 answers, the single-turn prompt over the same
  clean query in 17 of 20. With 5 sections instead of 10 it refused 4 of 17 on tune, with 10 none.
- The whole transcript in the prompt (`concat+transcript`) is no better than the old way: 80.5% against 79.2% of answers
  cite a grade-2 section; `notes` 96.1%.

### Cost and time

- The notes call: p50 0.9 s, p95 1.5 s, 879 tokens in and 68 out (about 0.0001 USD).
- Live turns, nothing cached, one at a time, Apple M4, 14 sessions of the tune half: p50 6.0 s → 6.4 s, max 7.0 s →
  8.1 s. "Not yet" and "done, next" need no search and no answer call: about 5.3 s → 0.7 s.
- The experiment: about 3,100 Haiku calls, 1.7 USD.

## The rule, clause by clause

1. Pooled nDCG@10 higher with Holm p < 0.05: **yes**. No kind loses more than 0.05: **no**, `device` loses 0.052.
   It gained 0.027 on tune; over both halves −0.013 (p 0.57), and one unaccented query (`040`) makes most of the
   difference. This is noise as far as the data can tell, but it also shows no gain. So the app joins an answer to
   "which appliance?" as before, without a notes call: for this kind before = after. Not run again; the tables show the
   design as frozen.
2. The app is right more often, and no kind loses more than 2 conversations: **yes** (`device` −1).
3. `rules` is 0.024 behind `notes` on held (p 0.15), just outside the 0.02 of the rule. The call also decides what a
   message is (`step`, `aside`, `stuck`), which the rules arm does not do.

## What changed in the app besides the notes

- "làm hết rồi", "chùi lưới lọc xong rồi" closed the session as fixed, because the rule only looked for "hết rồi" and
  "xong rồi". Found while writing the tests; `NOT_FIXED` in `agent/messages.py`. Not part of the numbers above.
- One reply in 705 on the held half was no JSON (arm `last`). The script first stopped on it; it now counts as no answer, as in
  the app. The only change after the freeze that touches the tables.

## Limits

- The users are simulated by Haiku 5.5, which also reads the messages; real users may write less clearly. Some `aside`
  messages contain a question, so answering it counts as right.
- One new message per session. Long chats with many corrections are not measured.
- Dev queries and Claude labels. The search system was tuned on the same dev queries; the comparison between the arms
  is fair, the absolute level is optimistic.
- "Right" is a rule about sources, the plan and names, not about how good the text is. That waits for the members'
  judging sheets.
- `step`: the notes query finds the step's own source less often (72.7% against 95.5% in the top 5), since it asks
  about a detail. The app therefore always puts the step's own sections first. Most of these questions have no answer
  in the KB, and the reply then says so.
- The code rule of G8 is not better here: 20 unreported codes in 141 answers, 18 before.
- Several users at once wait longer (4 parallel sessions: 10 to 18 s per turn on the M4), as before A4: the local
  reranker is the queue.

## Reproduce

```
cd backend
uv run --extra rag python scripts/multi_turn.py run held      # search and answers
uv run --extra rag python scripts/multi_turn.py app held      # the agent before and after
uv run --extra rag python scripts/multi_turn.py latency tune  # live
```

Frozen design: commit 5b1e4fc. At a later commit, `app` shows before = after for `device`.
