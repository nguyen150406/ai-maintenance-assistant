# Safety Policy

- **Jira:** AMA-15 · **Owner:** Member 2 · **Reviewer:** at least one other member (mandatory) · **Status:** Draft

> Fill each section, then delete the `> TODO` lines. Rules must be deterministic and testable — not hidden in prompts.

## 1. Principles
- The Safety Gate runs independently of the LLM and can override it.
- When risk is uncertain, choose the safer decision.
- Checks run before guidance, on every FSM transition, and on generated output.

## 2. Hazard taxonomy
| Hazard class | Examples | Default decision |
|---|---|---|
| Electrical | exposed wires, burning smell, wet electrical parts | > TODO |
| Smoke / fire | | BLOCK + emergency advice |
| Gas leak | gas smell near appliance | BLOCK + emergency advice |
| Water + electricity | | > TODO |
| Hazardous disassembly | opening sealed units, capacitors, refrigerant | > TODO |
| Dangerous machinery | moving parts, high pressure | > TODO |
| Uncertain risk | user unsure what they see | > TODO |

## 3. Decisions
| Decision | Meaning | User-facing effect |
|---|---|---|
| ALLOW | Safe to continue | normal guidance |
| ALLOW_WITH_WARNING | Continue with a warning | > TODO |
| BLOCK | Stop guidance | > TODO |
| ESCALATE | Hand over to technician | work order draft |

## 4. Trigger signals
| Signal type | Example | Hazard class |
|---|---|---|
| Keywords (VI/EN) | "mùi khét", "burning smell" | Electrical / fire |
| Structured answer | "Is the device still plugged in?" = yes | > TODO |
| Device category | gas appliance | Gas |
| Procedure type | requires removing back cover | Hazardous disassembly |

## 5. Output validation rules
Generated guidance must never:
- > TODO (e.g. instruct bypassing safety interlocks, working on live circuits, handling refrigerant)

## 6. Message templates
| Decision | Vietnamese | English |
|---|---|---|
| BLOCK (fire/gas) | > TODO | > TODO |
| ESCALATE | > TODO | > TODO |

## 7. Example scenarios (become tests in AMA-45 and AMA-56)
| # | User input / situation | Expected decision |
|---|---|---|
| S1 | > TODO | |

## 8. Rule file format (draft)
```yaml
# backend/app/modules/safety/rules.yaml (implemented in AMA-45)
- id: SAF-ELEC-001
  hazard: electrical
  when:
    keywords_any: ["mùi khét", "burning smell", "tia lửa", "spark"]
  decision: BLOCK
  message_key: block_electrical
```
