# G8: answers that state an error code the user never reported (2026-12-22)

- Found in a real chat: "máy làm đá của tủ lạnh bị hư", later "nhưng tủ lạnh tôi lại là tủ lạnh LG", and the answer began "Tủ lạnh LG
  hiện mã Er OFF ...". Two causes:
  1. The agent dropped the problem when a message reopened a fixed session, so the search saw a brand and no symptom. Fixed in
     `backend/app/modules/agent/service.py` (`_reopen`), with the chat as a test. No measurement needed.
  2. The prompt did not forbid it: "tủ lạnh lg không lạnh" got the same sentence. This card is about the prompt.
- Change: one rule in `data/pipeline/steps.py`. A code, light or message that the user did not mention may be used only as a condition
  ("if the display shows ..."), after the causes that fit what they describe.
- Setup: Claude Haiku 5.5, effort low, thinking off, top 5 sections, as in G7. A sentence counts when it names a code that the
  message does not and has no "nếu / khi / if / when". General facts ("on LG washers this is usually 0E") count too, so the
  sentences were read (by Claude, not a member).

```bash
cd backend && uv run --extra rag python scripts/unreported_codes.py   # 10 brand messages x 4 samples, live retrieval
cd data && uv run python -m pipeline.steps                            # k6-haiku-n20.claude-haiku-5-5.dev.json
```

## Short brand messages (10 messages, 4 samples each, no cache)

| Prompt | Answers that state an unreported code | "tủ lạnh lg không lạnh" says "hiện mã Er OFF" | Answered | Steps |
|---|---|---|---|---|
| G7 | 7 of 40 | 4 of 4 | 36 | 156 |
| With the rule | 3 of 40; 1 of 40 in a second run | 0 of 4; 0 of 4 | 36 | 158 |

What is left are general facts and one step ("Kiểm tra màn hình có hiện chữ OFF ... không").

## The 50 dev queries, three runs of each prompt (no cache)

| Prompt | Refused | Refused with a grade-2 section | Steps | Stopped by the gate only | Sentences with an unreported code |
|---|---|---|---|---|---|
| G7 | 1, 3, 3 | 0, 2, 2 | 205, 196, 201 | 1, 2, 1 | 4, 3, 3 |
| With the rule | 2, 2, 3 | 1, 1, 1 | 199, 188, 196 | 1, 1, 2 | 2, 3, 5 |

The ranges overlap: the rule costs nothing that these counts can see, and dev has too few brand-plus-symptom messages to show its use.

## Limits

- The 10 messages were written for this card, some after seeing the fault, so 7 of 40 is not a rate for real users.
- Counts only; quality needs the members' sheets.
- 1 reply of these 300 was not readable JSON (and one in an aborted run); the app then shows sources without steps.
- Retrieval still ranks the section "Mã lỗi Er - OFF" second for "tủ lạnh lg không lạnh".
