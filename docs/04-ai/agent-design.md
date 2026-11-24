# Diagnostic Agent Design

- **Status:** Draft
- Part A (diagnostic FSM): **AMA-14**, Member 2 · Reviewer: Member 3 (API/ERD)
- Part B (agent & tool contracts): **AMA-27**, Member 2 — written later

Principle: the LLM proposes; the FSM and the Safety Gate decide.

---

# Part A — Diagnostic FSM (AMA-14)

> Fill each section, then delete the `> TODO` lines.

## A1. States
| State | Purpose | Entry condition | Exit condition |
|---|---|---|---|
| IDENTIFY | Know brand/model/error code or symptom | session start | > TODO |
| SAFETY_CHECK | Check hazards before any guidance | > TODO | > TODO |
| RETRIEVE | Get compatible evidence | > TODO | > TODO |
| DIAGNOSE | Narrow down hypotheses with questions | > TODO | > TODO |
| GUIDE | Give one permitted step at a time | > TODO | > TODO |
| VERIFY | Check whether the step fixed the problem | > TODO | > TODO |
| RESOLVED | Terminal — problem fixed | > TODO | — |
| ESCALATED | Terminal — needs technician / work order | > TODO | — |
| BLOCKED | Terminal — unsafe or insufficient evidence | > TODO | — |

## A2. State diagram
```mermaid
stateDiagram-v2
  [*] --> IDENTIFY
  IDENTIFY --> SAFETY_CHECK
  SAFETY_CHECK --> RETRIEVE
  SAFETY_CHECK --> BLOCKED
  RETRIEVE --> DIAGNOSE
  DIAGNOSE --> GUIDE
  GUIDE --> VERIFY
  VERIFY --> RESOLVED
  VERIFY --> DIAGNOSE
  RESOLVED --> [*]
  ESCALATED --> [*]
  BLOCKED --> [*]
  %% TODO: add missing transitions (e.g. any state -> ESCALATED/BLOCKED on hazard)
```

## A3. Transition table
| From | To | Trigger / event | Guard condition |
|---|---|---|---|
| IDENTIFY | SAFETY_CHECK | > TODO | device or symptom known |
| > TODO | | | |

## A4. Global rules
- Safety interrupt: > TODO (any state → BLOCKED/ESCALATED when the Safety Gate fires).
- Limits: > TODO (max turns, max questions, max retries per state).
- Invalid transitions: > TODO (rejected and logged).

## A5. Session persistence
| Field | Type | Purpose |
|---|---|---|
| session_id | | |
| fsm_state | | |
| > TODO | | |
> Share this table with Member 3 for the ERD (AMA-18) and session API (AMA-17).

---

# Part B — Agent & Tool Contracts (AMA-27)
> Written in AMA-27.
