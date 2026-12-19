# A1 (AMA-157, AMA-87): clarifying questions vs single-shot retrieval

**Read this first.** The users are simulated and the first turns are derived: each first turn is a dev query with one slot cut out by rules, and a simulated user answers the agent's questions from the facts that were cut. This measures the mechanism (ask, merge the reply, retrieve again) on dev, not real users and not answer quality. Two users: a lookup user that says the cut words back (the most favourable case) and a Claude Haiku 5.5 user that words its reply as a chat message (less favourable).

## Question
Does a small agent that asks at most 2 clarifying questions end with a better ranked list than a single retrieval on an underspecified first turn, how close does it get to the full query, and how many of its questions are unnecessary?

## Setup
- System for every arm: `eval/systems/g5-minilm-stage.yaml` (current-best without its Haiku rerank, so that every retrieval of a conversation is free and the stop rule can read the mMiniLM top score), index `kb-2026-12-10-53593f`, dev, qrels of the original query (`d92a3874`). A section not in the qrels counts as not relevant.
- First turns (AMA-87, `data/pipeline/simulator.py`, `python -m pipeline.simulator`): for each dev query with a gold slot, the words of that slot are cut when the rules of `detect.py` find exactly one occurrence, no longer find the slot afterwards and see no other slot change. The cut value goes into `hidden_facts` (as an id) and the cut words into `removed`. Rows that share a 5-syllable sequence with the KB are dropped (the benchmark's leak check; none were). Files: `data/benchmark/retrieval/variants/dev.minus-{brand,category,code}.jsonl`, 18, 47 and 6 rows.
- Conversations: **pooled** = `minus-brand` + `minus-category`, 65 conversations from 47 queries (a query can be in both). Described only, no test: `minus-code` (6) and `native` (4: the ambiguous dev queries that carry `hidden_facts` themselves, `q-dev-018`, `019`, `020`, `025`).
- Users. The user knows the cut slot, the query's own `hidden_facts`, and its gold device and brand when the turn does not state them. A slot question sees that one fact; anything else gets "không biết" / "I don't know" (evaluation plan, M07.5).
  - `lookup`: replies with the cut words.
  - `haiku`: Claude Haiku 5.5 (effort low, thinking off) gets the first turn, the one fact as the vocabulary names it, and the question; its prompt (`simulator.PROMPT`) asks for one short reply in the first turn's register, in its own words, brand names and codes kept as written. Seeded: the seed is sent as request metadata, so it changes the cache key and not the prompt (Haiku 5.5 takes no sampling parameters); seed 0 is one draw. Replies are cached in `eval/cache/llm`.
- Agent (`data/pipeline/agent.py`), after Part A of `docs/04-ai/agent-design.md` on branch `docs/AMA-14-diagnostic-fsm`: IDENTIFY asks for a missing device (row 1), RETRIEVE with weak evidence asks for a missing brand or error code (row 8). The reply is appended to the query, which is then detected and retrieved again. At most 2 questions (the design allows 3); no cause questions (DIAGNOSE), no safety gate, no answer.
- Arms: single shot on the first turn; the original full query (upper bound); the agent with each user, asking for brand and code always (`ask-always`) or only while the top mMiniLM score is under the 25 %, 50 % or 75 % quantile of the single-shot top scores of the pooled conversations (−1.12, 0.81, 3.51). The quantiles come from the same conversations: a sweep, not a threshold to adopt (G5 chose none, AMA-144).
- Statistics: Δ = arm − base, mean over conversations; 95 % CI by bootstrap that resamples the 47 queries with their conversations (10,000 resamples); p = the plan's randomization test with signs flipped per query. Where the CI excludes 0 but p ≥ 0.05, the result is called borderline.
- Run: `cd data && python -m pipeline a1` → `a1.dev.md` (every table below), `arms.dev.jsonl` (summary, all deltas), `conversations.dev.jsonl` (every turn, reply and score), `runs/dev/` (top 10 of single shot and ask-always, for pooling). The full-query arm equals the harness's `error-analysis/g5-minilm-stage.dev.json` on 71 of 71 conversations.

## Results, pooled (n = 65 conversations, 47 queries)

| Arm | nDCG@10 | Δ nDCG@10 vs single shot | MRR@10 | Δ MRR@10 | Grade 2 in top 5 | Δ points | Δ nDCG@10 vs full query |
|---|---|---|---|---|---|---|---|
| single shot | 0.520 | | 0.791 | | 83.1 % | | −0.089 [−0.145, −0.033], p 0.003 |
| full query (upper bound) | 0.609 | +0.089 [0.033, 0.145], p 0.003 | 0.844 | +0.053 [−0.026, 0.137], p 0.21 | 87.7 % | +4.6 [−3.2, 12.5], p 0.45 | |
| ask-always, lookup | 0.603 | +0.082 [0.031, 0.134], p 0.003 | 0.855 | +0.064 [−0.017, 0.150], p 0.15 | 90.8 % | +7.7 [1.6, 14.5], p 0.064 | −0.007 [−0.028, 0.014], p 0.53 |
| ask-below-q25, lookup | 0.589 | +0.069 [0.021, 0.120], p 0.006 | 0.858 | +0.068 [−0.009, 0.149], p 0.11 | 87.7 % | +4.6 [−1.6, 11.5], p 0.38 | −0.020 [−0.052, 0.012], p 0.24 |
| ask-below-q50, lookup | 0.589 | +0.069 [0.021, 0.119], p 0.006 | 0.857 | +0.066 [−0.010, 0.148], p 0.11 | 87.7 % | +4.6 [−1.6, 11.5], p 0.38 | −0.021 [−0.049, 0.006], p 0.17 |
| ask-below-q75, lookup | 0.604 | +0.084 [0.034, 0.135], p 0.002 | 0.852 | +0.061 [−0.021, 0.147], p 0.17 | 89.2 % | +6.2 [0.0, 13.6], p 0.22 | −0.005 [−0.025, 0.015], p 0.63 |
| ask-always, haiku | 0.572 | +0.052 [0.001, 0.105], p 0.058 | 0.825 | +0.034 [−0.041, 0.111], p 0.39 | 90.8 % | +7.7 [1.6, 14.7], p 0.062 | −0.037 [−0.076, −0.000], p 0.067 |
| ask-below-q25, haiku | 0.563 | +0.043 [−0.002, 0.093], p 0.076 | 0.836 | +0.045 [−0.029, 0.122], p 0.25 | 87.7 % | +4.6 [0.0, 10.6], p 0.25 | −0.046 [−0.090, −0.003], p 0.047 |
| ask-below-q50, haiku | 0.562 | +0.042 [−0.003, 0.092], p 0.083 | 0.827 | +0.036 [−0.034, 0.109], p 0.32 | 87.7 % | +4.6 [0.0, 10.6], p 0.25 | −0.047 [−0.088, −0.008], p 0.029 |
| ask-below-q75, haiku | 0.578 | +0.058 [0.009, 0.108], p 0.028 | 0.822 | +0.031 [−0.044, 0.108], p 0.43 | 89.2 % | +6.2 [1.5, 12.7], p 0.13 | −0.031 [−0.070, 0.004], p 0.11 |

Haiku user vs lookup user, same policy, Δ nDCG@10: −0.030 [−0.068, 0.003], p 0.11 (ask-always); −0.026 to −0.027, p 0.147 to 0.155, for the three thresholds.

| Arm | Questions / conv. | Conv. with a question | Unnecessary question | Questions answered "không biết" | Retrievals / conv. | judged@10 | nDCG@10, judged sections only |
|---|---|---|---|---|---|---|---|
| single shot | 0 | 0 % | | | 1 | 0.912 | 0.535 |
| full query | 0 | 0 % | | | 1 | 1.000 | 0.609 |
| ask-always, lookup | 1.82 | 100 % | 50.8 % | 51 of 118 | 2.03 | 0.989 | 0.605 |
| ask-below-q25, lookup | 0.85 | 73.8 % | 36.9 % | 7 of 55 | 1.74 | 0.958 | 0.596 |
| ask-always, haiku | 1.82 | 100 % | 50.8 % | 51 of 118 | 2.03 | 0.975 | 0.577 |
| ask-below-q25, haiku | 0.88 | 73.8 % | 36.9 % | 9 of 57 | 1.74 | 0.948 | 0.572 |

"Unnecessary question" = the agent asked although the single shot already had a grade-2 section at rank 1. The other thresholds are in `a1.dev.md`. 83 (query, section) pairs in the arms' top 10 are not in the qrels; the last column scores the lists with them removed, and the single-shot Δ of `ask-always` stays significant with the lookup user (+0.069 [0.018, 0.122], p 0.011) and is not significant with the Haiku user (+0.042 [−0.009, 0.095], p 0.12).

## Described only (no test)

**`minus-code`, n = 6** (`q-dev-001`, `003`, `004`, `005`, `006`, `015`): nDCG@10 single shot 0.290, full query 0.615, ask-always 0.615 (lookup) and 0.662 (haiku). The threshold arms (q25, q50) end at 0.290: the single-shot top score of these turns is high although the code is missing, so the agent does not ask for it. The cut leaves wording like "samsung báo, giặt xong…" (the word before the code stays).

**`native`, n = 4**: single shot 0.421, ask-always 0.487 (lookup) and 0.466 (haiku). The two queries the error analysis (`eval/results/error-analysis/README.md`, addendum 2026-12-19) left as "ambiguous, needs a clarifying question" behave differently:
- `q-dev-020` ("nó không lên nguồn nữa, bấm nút nào cũng im", no device): the agent asks device and brand, both users answer "tivi" and "Samsung", nDCG@10 0.169 → 0.358.
- `q-dev-018` ("máy giặt cứ dừng giữa chừng"): the agent asks the brand and the code; "Panasonic" lowers nDCG@10 0.140 → 0.045 (lookup) and 0.000 (haiku), the code gets "không biết". The fact that matters (it stops at the spin step with the load on one side) is a cause question, the DIAGNOSE state of the design, which A1 does not have.

## What the numbers say
- **With the lookup user the agent recovers almost all of the full query's gain**: ask-always +0.082 nDCG@10 over the single shot (p 0.003), and no significant difference from the full query (−0.007, p 0.53). This is close to true by construction: the agent appends the cut words.
- **With the Haiku user the gain is smaller and borderline**: ask-always +0.052 [0.001, 0.105], p 0.058; only q75 is significant (+0.058, p 0.028). The Haiku user vs the lookup user: no significant difference (−0.030, p 0.11).
- **Where the Haiku user loses** (read from `conversations.dev.jsonl`): the reply is appended as it is, and its chat words enter the query. The same device answered with filler drops the list: `q-dev-008` minus-category "fridge" 0.712 vs "It's the fridge." 0.000; `q-dev-038` "tivi" 0.810 vs "Là tivi." 0.373; `q-dev-033` "tu lanh" 0.493 vs "Là tủ lạnh." 0.090. Some go the other way (`q-dev-005` "May lạnh" +0.399 over "dieu hoa"). Merging only the detected slot value instead of the raw reply is the obvious next arm; it is not tested here.
- **The Haiku user's wording**: of its 50 replies to the device question, 41 repeat the lookup user's words (case and diacritics ignored): a device has few everyday names. Of the 42 Vietnamese ones, 10 drop the diacritics of an accented first turn ("May giat Panasonic.") and 4 add diacritics to an unaccented one, against the prompt's "same register". Each reply states only the asked fact, sometimes with the device of the first turn ("May giat Panasonic."); each question sees one fact.
- **MRR@10**: no arm differs significantly from the single shot, the full query included.
- **Cost of asking**: ask-always asks 1.82 questions per conversation and 51 of 118 get "không biết" (mostly the error code, which most queries never had). Half the conversations (50.8 %) get a question the single shot did not need. The q25 threshold halves the questions (0.85) and keeps a significant gain with the lookup user (+0.069, p 0.006) but not with the Haiku user (+0.043, p 0.076); it never asks for a missing code when the score is high (`minus-code`).

## Decision proposed
Keep the device question (design row 1) and the brand / code questions; do not adopt a score threshold from this sweep. Before A1 is used in the product, test merging the detected slot value instead of the raw reply (one arm, same conversations, no new LLM call). Whether asking improves answers is pending the members' sheets; nothing here judges answers.

## Limits
- Simulated users and derived first turns. Cutting a slot leaves turns a user would not type ("my makes a loud clanking sound", "smart keeps dropping the wifi connection") and keeps residual cues ("cục nóng", "dàn lạnh", "tủ", a model code), so the first turns are both harder and easier than real ones in ways not measured.
- The lookup user hands back the exact cut words: its numbers are an upper bound of the mechanism, not an estimate.
- One Haiku draw (seed 0); the spread over seeds is not measured.
- `minus-category` includes `q-dev-018` and `q-dev-025`, which are already ambiguous: the cut removes their only stated slot.
- The thresholds are quantiles of the same conversations; the conversations of one query are not independent (the CIs resample queries for that reason).
- 83 unjudged pairs in the top 10 count as not relevant; pooling `runs/dev/` and labelling them would remove that bias.
- `minus-code` (6) and `native` (4) are too small to test. Dev only; latency not measured; the system is current-best without its Haiku rerank.

## Cost
79 Claude Haiku 5.5 calls (one per distinct reply), 21,509 input and 626 output tokens, 0.0025 USD (`eval/cache/llm/usage.jsonl`, 2026-12-19). A rerun reads the cache: 0 calls.
