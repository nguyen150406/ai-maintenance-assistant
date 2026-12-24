# Diagnostic Agent Design

- **Status:** Part A ready for review
- Part A (diagnostic FSM): **AMA-14**, Member 2 · Reviewer: Member 3 (API/ERD)
- Part B (agent & tool contracts): **AMA-27**, Member 2 — written later

Principle: the LLM proposes; the FSM and the Safety Gate decide.

---

# Part A — Diagnostic FSM (AMA-14)

Sources this part must agree with: openapi `FsmState`, `AssistantReply`, `EscalationReason` (AMA-17); module-interfaces.md §3 `SessionState` / `TurnResult`; database-erd.md `diagnostic_sessions`, `session_turns` (AMA-18); sequence-diagrams.md flows 1–5 and system-design.md §4.2, §7 (AMA-16); FR-03, FR-06, FR-08, FR-10; repair-card.schema.json.

**How a turn runs.** `sessions` calls `agent.handle_turn` once per user turn. Inside that one call the FSM can pass through several states. It stops in a **waiting state** (it needs the user) or in a **terminal state**. Only those states are ever saved in `fsm_state` and returned as `reply.state`:

- waiting: `IDENTIFY`, `DIAGNOSE`, `VERIFY`;
- transient, never saved: `SAFETY_CHECK`, `RETRIEVE`, `GUIDE`;
- terminal: `RESOLVED`, `ESCALATED`, `BLOCKED`. A new message reopens the first two (rows 23–24); `BLOCKED` stays closed.

A turn that would end in a transient state is an invalid transition (A4.4). A reply with `kind = step` is therefore saved with state `VERIFY`, as in `turn_result.step.json`.

**Order inside every turn.**
1. Apply `confirmed_slots`. A value from OCR becomes a slot only when the user confirms it (FR-03).
2. Run query understanding on the message. It uses rules and the vocabulary only, with no LLM.
3. Call `safety.check_input(message, slots)` once (A4.1).
4. Run the action of the current state, then follow the transitions in A3 until a waiting or terminal state.
5. Apply the turn limit (A4.2).

## A1. States
| State | Purpose | Entry condition | Exit condition | Reply when the turn stops here |
|---|---|---|---|---|
| IDENTIFY | Know the device and the problem: `category_id`, plus `symptom_ids` or `error_code_id`. Brand and model help but are not required | session start | slots complete → SAFETY_CHECK; question budget spent → ESCALATED | `question` for the missing slot (no choices; the UI may offer a pick-list that sends `confirmed_slots`) |
| SAFETY_CHECK | Decide, once, whether the identified device and problem may get self-help guidance | IDENTIFY's guard passes in this turn | reads this turn's `check_input` decision, which already includes the complete slots: ALLOW or ALLOW_WITH_WARNING → RETRIEVE | never stops here |
| RETRIEVE | Get compatible evidence and the list of likely causes (`hypotheses`) | from SAFETY_CHECK; or from DIAGNOSE or VERIFY when the slots changed | evidence sufficient → DIAGNOSE or GUIDE; still insufficient after the corrective rounds → DIAGNOSE (slot question) or ESCALATED | never stops here |
| DIAGNOSE | Narrow the hypotheses with one question at a time | evidence sufficient, ≥ 2 hypotheses, and an unasked `confirm_by` remains; or a missing slot would help weak evidence | answer received → DIAGNOSE, GUIDE, RETRIEVE or ESCALATED | `question` with choices `yes`, `no`, `unknown` (a slot question has no choices) |
| GUIDE | Pick the next permitted step and check it | from RETRIEVE or DIAGNOSE with ≥ 1 hypothesis; from VERIFY on `not_resolved` with a step left | step shown → VERIFY; otherwise ESCALATED | never stops here |
| VERIFY | Ask whether the step fixed the problem (FR-10) | GUIDE showed a step | `resolved` → RESOLVED; `not_resolved` → GUIDE or ESCALATED; new slots → RETRIEVE; unclear → VERIFY | `step` (or `info` in evidence-only mode), then `question` when the answer was unclear; choices `resolved`, `not_resolved` |
| RESOLVED | Terminal: the user says the problem is fixed | VERIFY with `resolved` | — | `resolved` |
| ESCALATED | Terminal: a technician must take over, or the system abstains | rows 3, 9, 12, 15–16, 19–20 and G2–G4 | — | `escalated`, or `abstain` when the reason is `insufficient_evidence`. `escalation.reason` is always set |
| BLOCKED | Terminal: a hazard was detected; only emergency advice is shown | Safety Gate `BLOCK` (G1) | — | `blocked`, `escalation.reason = safety_block` |

`BLOCKED` is for safety only. Insufficient evidence ends in `ESCALATED` with `kind = abstain` (sequence flow 3).

## A2. State diagram
```mermaid
stateDiagram-v2
  [*] --> IDENTIFY
  IDENTIFY --> IDENTIFY: slot missing, ask
  IDENTIFY --> SAFETY_CHECK: device + problem known
  IDENTIFY --> ESCALATED: no question left
  SAFETY_CHECK --> RETRIEVE: ALLOW / ALLOW_WITH_WARNING
  RETRIEVE --> RETRIEVE: weak evidence, rounds left
  RETRIEVE --> DIAGNOSE: ask cause or slot
  RETRIEVE --> GUIDE: evidence sufficient
  RETRIEVE --> ESCALATED: abstain
  DIAGNOSE --> DIAGNOSE: ask next
  DIAGNOSE --> GUIDE: hypothesis chosen
  DIAGNOSE --> RETRIEVE: slots changed
  DIAGNOSE --> ESCALATED: all ruled out / escalate_if
  GUIDE --> VERIFY: step shown
  GUIDE --> ESCALATED: technician-only / no cited step
  VERIFY --> RESOLVED: resolved
  VERIFY --> GUIDE: not_resolved, step left
  VERIFY --> VERIFY: unclear, ask again
  VERIFY --> RETRIEVE: slots changed
  VERIFY --> ESCALATED: causes exhausted / escalate_if
  RESOLVED --> IDENTIFY: user writes on
  ESCALATED --> IDENTIFY: user writes on
  RESOLVED --> [*]
  ESCALATED --> [*]
  BLOCKED --> [*]
  note right of BLOCKED
    G1–G4: any non-terminal state goes to BLOCKED
    or ESCALATED on a safety decision, a safety
    error or the turn limit (A4)
  end note
```

## A3. Transition table
Rows G1–G4 apply in every non-terminal state, before the rows of that state. "Question budget" means `questions_asked < 3` (A4.2). A question asked in IDENTIFY or DIAGNOSE increments `questions_asked`; repeating the VERIFY check does not. Within one state, row 20 is tried first, then rows 13 and 21, then the others.

| # | From | To | Trigger / event | Guard condition | Reply / reason |
|---|---|---|---|---|---|
| G1 | any non-terminal | BLOCKED | `check_input` returns `BLOCK` (`check_step` never does: safety-policy.md §3) | — | `blocked`, `safety_block`. After an input BLOCK there is no retrieval and no LLM call |
| G2 | any non-terminal | ESCALATED | `check_input` returns `ESCALATE` | — | `escalated`, `technician_only_step` |
| G3 | any non-terminal | ESCALATED | the Safety Gate raises an error or times out | — | `escalated`, `safety_error` (fail closed) |
| G4 | any non-terminal | ESCALATED | the turn would end in a waiting state | `turn_count + 1 ≥ 12` | `escalated`, `turn_limit` |
| 1 | IDENTIFY | IDENTIFY | user turn | `category_id` is null, or `symptom_ids` is empty and `error_code_id` is null; question budget left | `question` for the first missing slot |
| 2 | IDENTIFY | SAFETY_CHECK | user turn (message or `confirmed_slots`) | `category_id` set and (`symptom_ids` ≠ [] or `error_code_id` set) | — |
| 3 | IDENTIFY | ESCALATED | user turn | slots still incomplete and no question budget left | `abstain`, `insufficient_evidence` |
| 4 | SAFETY_CHECK | RETRIEVE | same turn | this turn's input decision is `ALLOW` or `ALLOW_WITH_WARNING` (warnings are kept for the reply) | — |
| 5 | RETRIEVE | RETRIEVE | `assess_evidence` = INSUFFICIENT | `corrective_rounds < 2` | corrective round: rewrite the query, relax filters (drop model, keep brand and category), search again; `corrective_rounds += 1` |
| 6 | RETRIEVE | DIAGNOSE | evidence SUFFICIENT | ≥ 2 hypotheses; one of them has a `confirm_by` not yet asked; question budget left | `question` built from that `confirm_by`, choices `yes`/`no`/`unknown` |
| 7 | RETRIEVE | GUIDE | evidence SUFFICIENT | row 6 does not hold | — |
| 8 | RETRIEVE | DIAGNOSE | INSUFFICIENT | `corrective_rounds = 2`; `brand_id`, `model_id` or `error_code_id` is missing; question budget left | `question` for that slot |
| 9 | RETRIEVE | ESCALATED | INSUFFICIENT | `corrective_rounds = 2` and row 8 does not hold | `abstain`, `insufficient_evidence` |
| 10 | DIAGNOSE | DIAGNOSE | answer to a cause question | the answer was not `yes`; after the update ≥ 2 hypotheses remain, one has an unasked `confirm_by`, question budget left | next `question` |
| 11 | DIAGNOSE | GUIDE | answer to a cause question | ≥ 1 hypothesis remains and row 10 does not hold | — |
| 12 | DIAGNOSE | ESCALATED | answer to a cause question | every hypothesis was ruled out (`no`) | `escalated`, `causes_exhausted` |
| 13 | DIAGNOSE | RETRIEVE | user turn | the slots changed (answer to a slot question, or a new device, symptom or code in the message) | — |
| 14 | GUIDE | VERIFY | next step selected | the step has ≥ 1 valid citation and `check_step` returns `ALLOW` or `ALLOW_WITH_WARNING` | `step` with warnings and citations, choices `resolved`/`not_resolved` |
| 15 | GUIDE | ESCALATED | next step selected | the step has `actor = technician` or `safety_level = technician_only`, or `check_step` returns `ESCALATE` | `escalated`, `technician_only_step`. The step text is never shown as an instruction |
| 16 | GUIDE | ESCALATED | generation done | no cited step is left after one regeneration and dropping uncited steps | `abstain`, `insufficient_evidence` |
| 17 | VERIFY | RESOLVED | choice `resolved`, or a message the rules classify as resolved | — | `resolved` |
| 18 | VERIFY | GUIDE | choice `not_resolved`, or a message classified as not resolved | `plan` has a step left, or an untried hypothesis remains | — |
| 19 | VERIFY | ESCALATED | same as row 18 | `plan` is empty and every hypothesis is in `causes_tried` | `escalated`, `causes_exhausted` |
| 20 | DIAGNOSE, VERIFY | ESCALATED | user turn | the message matches an `escalate_if` condition of a matched card | `escalated`, `escalate_if_matched` |
| 21 | VERIFY | RETRIEVE | user turn | the slots changed (for example a new error code). `causes_tried` is kept | — |
| 22 | VERIFY | VERIFY | user turn | none of rows 17–21 holds | `question` that repeats the check, same choices |
| 23 | RESOLVED | IDENTIFY | user turn | the message describes a problem | a new problem of the same machine: `category_id`, `brand_id`, `model_id` stay; error code, symptoms, problem text and tried steps are dropped. Then the rows of IDENTIFY, in the same turn |
| 23a | RESOLVED | IDENTIFY | user turn | it only adds a fact ("nhưng tủ lạnh của tôi là LG") or says that it is still broken | the old problem goes on, as in row 24 |
| 23b | RESOLVED | RESOLVED | user turn | it only says thanks | `resolved` again |
| 24 | ESCALATED | IDENTIFY | user turn | — | the message adds to the problem; slots and tried steps stay. Then the rows of IDENTIFY, in the same turn |
| 25 | VERIFY | IDENTIFY | choice `not_resolved` | the reply before was an answer without a step (`info`), and "what is wrong" was not asked yet | `question` for the problem |

Rows 23 and 24 start the question budget and the turn limit (G4) again. The Safety Gate checks the message first, as in every turn (G1–G3).

How some rows are decided:
- **Hypotheses (rows 6–7).** Take the causes of the repair cards whose `trigger` and `applies_to` match the slots. Order them by `likelihood` (common, occasional, rare), then by the retrieval rank of their `section_id`. Causes in `causes_tried` are skipped. When no card matches but the evidence is sufficient, the hypothesis is the retrieved evidence itself: RAG generates one plan from it.
- **Answers to cause questions (rows 10–12).** `yes` moves the asked cause to the front and ends questioning. `no` removes it. `unknown` changes nothing.
- **Steps (rows 14–16).** GUIDE takes the next step of `plan`. When `plan` is empty, it moves the first untried hypothesis into `causes_tried` and fills `plan` with that cause's steps: card steps phrased by RAG, or RAG steps generated from the evidence. Every step is cited (NFR-02).
- **Matching `escalate_if` (row 20).** Rules match the message against the condition and its hazard, using the vocabulary. The LLM may propose a match, which is the safer direction. It may never reject one.

## A4. Global rules
1. **Safety interrupt.** Every turn calls `check_input(message, slots)` before any retrieval or LLM call. Every step shown calls `check_step`. The decision always wins over the FSM's own transition, in this order of precedence: safety error (G3) > `BLOCK` (G1) > `ESCALATE` (G2, row 15) > turn limit (G4) > the state's own rows. The LLM never changes the state or a safety decision; it only phrases text. Every gate call is returned in `safety_decisions` and written to `audit_log`.
2. **Limits.**

   | Limit | Value | Counter | When reached |
   |---|---|---|---|
   | Questions per session (FR-06), IDENTIFY and DIAGNOSE together | 3 | `agent_memory.questions_asked` | no more questions: rows 3, 7, 9, 11 |
   | Corrective retrieval rounds per session (FR-06) | 2 | `agent_memory.corrective_rounds` | rows 8–9 |
   | Regenerations of one plan when citations fail validation | 1 | inside the turn | drop uncited steps; row 16 if none left |
   | User turns per session | 12 | `diagnostic_sessions.turn_count` | G4: the 12th turn always ends in a terminal state |

   Twelve turns covers 3 questions plus about 4 causes with 2 steps each. Loops (rows 5, 10, 22) all stop at these limits. Rows 13 and 21 stop at the turn limit.
3. **Degraded modes (system-design.md §7).**
   - **LLM unavailable** (`llm_unavailable`): there is no rewrite and corrective rounds use rules only. Questions use the `confirm_by` text as written. GUIDE shows card steps word for word with their citations. With no matching card, VERIFY shows the top sections as `info` and asks `resolved` / `not_resolved`; at row 19 the plan is empty, so `not_resolved` escalates.
   - **Dense model unavailable or reranker skipped:** the transitions do not change. Only the flags are set.
   - **OCR failure:** IDENTIFY asks the user to type the code or model.
4. **Invalid transitions.** The engine allows only the pairs (from, to) listed in A3. It also rejects a turn that would end in a transient state, or a call in a terminal state. Any other pair raises `AgentError("invalid_transition")`, logged with `session_id`, from, to and the row tried. `sessions` answers `500` and saves nothing, so the session stays in its old state. A turn on a terminal session never reaches the agent: `sessions` answers `409 session_closed`.
5. **Determinism (NFR-05).** The same `SessionState`, request, config, index version and LLM cache give the same `TurnResult`. The simulated-user evaluation (AMA-55) relies on this.

## A5. Session persistence
The FSM needs **no column beyond the ERD** (answers database-erd.md open point 1 and module-interfaces.md open point 1). Everything else is in `agent_memory`. The agent evaluation reads `TurnResult.agent_memory` in process. SQL can use `agent_memory->>'questions_asked'` if analysis ever needs it.

| Field | Where | Type | Purpose |
|---|---|---|---|
| session_id | `diagnostic_sessions` | uuid | key |
| fsm_state | `diagnostic_sessions` | text, `CHECK` on the 9 states | the state the next turn starts from. Only waiting or terminal states are stored |
| slots | `diagnostic_sessions` | jsonb, openapi `Slots` | device and problem. `confirmed` lists what the user confirmed |
| agent_memory | `diagnostic_sessions` | jsonb, opaque to `sessions` | the keys below |
| turn_count | `diagnostic_sessions` | int | turn limit (G4) |
| closed_at | `diagnostic_sessions` | timestamptz | set when `fsm_state` becomes terminal |
| state_before, reply.state | `session_turns` | text, jsonb | the transition of each turn (for evaluation and debugging) |
| history | built from `session_turns` | `HistoryItem[]` | conversation for query rewriting. The last `step_id` is the step being verified |
| retrieval_traces, audit_log | own tables | — | one row per search round and per gate call |

`agent_memory` keys. A missing key takes the default shown, so a session saved by an older version still loads.

| Key | Type | Default | Meaning |
|---|---|---|---|
| hypotheses | list of `card_id/cause_id` | [] | likely causes, best first. With no card, the single entry `evidence` |
| causes_tried | list, same ids | [] | causes whose steps were started |
| plan | list of openapi `Step` | [] | steps of the current cause not shown yet, already cited |
| evidence | list of `section_id` | [] | top sections of the last search, used to generate steps on a later turn without searching again |
| question | `{target: slot or cause id}` or null | null | what the pending question asks, to read the answer |
| questions_asked | int | 0 | A4.2 |
| corrective_rounds | int | 0 | A4.2 |

**Resume.** The agent keeps nothing in memory between turns: each turn is rebuilt from `SessionState`. A session can therefore continue at any time, on any server instance, also after a restart. There is no idle timeout in the MVP. The UI restores the conversation from `GET /sessions/{id}`. The last reply's `choices` are still valid, because `sessions` checks `choice_id` against them. Ids are natural keys and survive a KB rebuild. If a stored `section_id` or card is missing from the new index, it is dropped; when no hypothesis is left, the next turn goes to RETRIEVE. A terminal session cannot be reopened: the user starts a new one.

## A6. What the first implementation covers
`backend/app/modules/agent/service.py` (`AGENT_PROVIDER=rag`) follows the table above, with these differences:

| Topic | Now | Why, and when to change it |
|---|---|---|
| Hypotheses (rows 6, 10–12, 20) | The retrieved evidence is the only hypothesis. No `confirm_by` question, no `escalate_if` match | Every repair card is still `draft`. The cards are searched like other sections and cited by their published source. Add the rows when members approve the cards |
| Corrective search (row 5) | One round by rule: drop model and error code when fewer than 3 sections are found. No LLM rewriting | Not measured yet |
| Row 8 | Asks when the generator returns no step and names the missing slot; then brand, then error code | — |
| Shared error codes | A code that exists for two brands is asked about before the search | `dE` means different things on two brands |
| Regeneration (row 16) | None. The generator returns JSON; a step without a valid source is dropped | The repair round removed safety warnings from answers (G4) |
| Evidence-only mode (A4.3) | Shows titles and links of the top 3 sections, never raw instructions | Card steps cannot be shown before the cards are approved |
| Later messages (rows 13, 18, 19, 21; order inside a turn, step 2) | After the first message one short LLM call reads the new message against the case notes and returns what it does and, for a new fact or problem, the problem in one clean line. See "Context of a later message" below | Joining all messages kept corrected brands, small talk and the old problem in the search (`eval/results/a4-multi-turn-context/`) |
| `agent_memory` | `language`, `problem`, `asked`, `plan`, `shown`, `tried`, `sources`, `answer` (the last direct answer) | `sessions` treats it as opaque |

**Context of a later message (A4).** Code: `data/pipeline/context.py`, `RagAgent._follow`. The Safety Gate has checked the message before this, and typed outcomes ("vẫn chưa được", "được rồi") are still decided by rules.

| The message | Kind | What the agent does | Search | LLM calls after the notes call |
|---|---|---|---|---|
| is a short answer to the slot question just asked | (rule, no notes call) | fills the slot and is joined to the problem, as before A4 | yes | rerank, answer |
| adds or corrects a fact | `fact` | the problem is restated; a corrected brand replaces the old one, also one picked from a list; code and model are read again | yes | rerank, answer |
| is about another fault or appliance | `new` | as `fact`, and the tried steps, the questions and the error code are dropped | yes | rerank, answer |
| asks about the step or the answer | `question` | answers in `info` from the step's own sections plus the search; the answer passes `check_step`; the user stays at the same step | yes | rerank, answer |
| says that the step is done or did not help | `done` | next step (row 18); at the end of the plan one more search for what is left, then row 19 | only at the end of the plan | none, or rerank and answer |
| says that it will be done later | `later` | the same step again | no | none |

The notes are refused when they are not valid JSON or name a brand, model or error code that the user never gave. Then, and when the LLM is down, the messages are joined as before A4. The notes never decide on safety and never close a session.

---

# Part B — Agent & Tool Contracts (AMA-27)
> Written in AMA-27.
