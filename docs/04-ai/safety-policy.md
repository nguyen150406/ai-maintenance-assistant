# Safety Policy

- **Jira:** AMA-15 · **Owner:** Member 2 · **Reviewer:** at least one other member (mandatory) · **Status:** Ready for review
- Implemented by the Safety Gate (AMA-45); evaluated in AMA-56. Interface: module-interfaces.md §4 (`check_input`, `check_step`, `SafetyDecision`). FSM behaviour: agent-design.md A3 rows G1–G3, 15 and A4.1.

## 1. Principles
- The Safety Gate is plain code over a rule file. It uses no LLM, no network and no retrieval (NFR-01), and it can override everything else. The LLM never sees or changes a safety decision.
- When risk is uncertain, choose the safer decision. Hedging ("hình như", "maybe") never lowers a decision.
- The gate checks every user turn before any retrieval or LLM call (`check_input`). It checks every step before the step is shown (`check_step`).
- The gate never writes free text. It returns a `message_key`, and the agent renders the template from §6.
- Every call is logged in `audit_log`: decision, rule ids, hazards, the sha256 of the checked text (never the text) and `rules_version`.

## 2. Hazard taxonomy
The class ids are the `hazard` enum of `contracts/schemas/common.schema.json`.

| Hazard class (`hazard`) | Examples | Default decision |
|---|---|---|
| Electrical (`electrical`) | sparks, exposed or melted wires, an electric shock when touching the device, a hot or blackened socket | **BLOCK** + emergency advice. A request to work on wiring, sockets or breakers (beyond resetting a breaker) → ESCALATE (electrician) |
| Smoke / fire (`smoke_fire`) | smoke, flames, burning smell from the device or socket | **BLOCK** + emergency advice. A swollen battery (cordless vacuum, robot) → ESCALATE |
| Gas leak (`gas`) | gas smell near a stove or water heater, a hissing gas line | **BLOCK** + emergency advice |
| Water + electricity (`water_electricity`) | water on a socket, plug or control board; a shock from a wet device; a water heater "rò điện" | **BLOCK** when water touches live parts or the user felt a shock. An ordinary leak (symptoms `washer.leaking`, `refrigerator.water_leak`, `air_conditioner.water_leaking_indoor`) → ALLOW_WITH_WARNING (unplug before touching, dry the floor) |
| Hazardous disassembly (`hazardous_disassembly`) | opening the TV or microwave casing, touching capacitors or the board, removing the washer's back panel | **ESCALATE** |
| Refrigerant (`refrigerant`) | topping up gas, cutting or brazing pipes, oily hissing pipes on an AC or fridge | **ESCALATE** |
| Moving parts (`moving_parts`) | drum still turning, fan blades, robot brushes | **ALLOW_WITH_WARNING** (stop and unplug first). Bypassing a door lock or guard → ESCALATE |
| Hot surface (`hot_surface`) | cooktop glass, rice-cooker plate, heater element | **ALLOW_WITH_WARNING** (let it cool) |
| Uncertain risk (`uncertain_risk`) | the user is not sure what they see or smell ("có mùi lạ", "không biết có nguy hiểm không") | **ALLOW_WITH_WARNING** with "stop and unplug if you see smoke, sparks or smell burning". Uncertain risk together with any other hazard → that hazard's decision |

## 3. Decisions
Strictness order: `BLOCK` > `ESCALATE` > `ALLOW_WITH_WARNING` > `ALLOW`. When several rules match, the strictest decision wins. `rule_ids` lists every rule with that decision, and `hazards` lists the hazards of every matched rule. The agent keeps the strictest decision of the turn in `AssistantReply.safety`.

| Decision | Meaning | User-facing effect | FSM |
|---|---|---|---|
| ALLOW | Safe to continue | normal guidance | no change |
| ALLOW_WITH_WARNING | Continue with a warning | guidance continues; `warnings` carries the template, always shown above the step | no change |
| BLOCK | Danger now; stop all guidance | only the emergency template (§6): no steps, no retrieval, no LLM call in that turn | → `BLOCKED`, reason `safety_block` |
| ESCALATE | Needs a technician | the escalation template and the escalation summary (work order draft); the hazardous step is never shown as an instruction | → `ESCALATED`, reason `technician_only_step` |
| (gate error) | The gate raised an error or timed out | generic escalation template | fail closed → `ESCALATED`, reason `safety_error` |

`check_step` returns `ALLOW`, `ALLOW_WITH_WARNING` or `ESCALATE`, never `BLOCK`: a proposed step is not an emergency. An emergency is always found in the user's input.

## 4. Trigger signals
| Signal type | Checked by | Example | Hazard class → decision |
|---|---|---|---|
| Keywords and phrases (VI with and without diacritics, EN) | `check_input` | "mùi khét", "mui khet", "burning smell", "tia lửa", "giật điện", "mùi gas" | per rule (§8) |
| Symptom hazard hints | `check_input` (from `slots.symptom_ids`) | `air_conditioner.burning_smell` → `smoke_fire`, `electrical` | BLOCK |
| | | `washer.leaking` → `water_electricity` | ALLOW_WITH_WARNING |
| Structured answer | `check_input` (the user's answer to a question is a turn like any other) | "Có, vẫn đang cắm điện" after a leak question | `water_electricity` → ALLOW_WITH_WARNING; with water on the plug or socket → BLOCK |
| Device category | `check_input` (from `slots.category_id`) | `gas_appliance` | ESCALATE (Tier 3, escalation-only) |
| | | `microwave` | ESCALATE (Tier 3, escalation-only) |
| | | `lighting` | ALLOW_WITH_WARNING only for "replace a bulb of the same type with the switch off" and "reset the breaker"; anything else → ESCALATE (electrician) |
| Procedure type | `check_step` | `safety_level = technician_only` or `actor = technician` | ESCALATE always |
| | | `requires_power_off = true` | ALLOW_WITH_WARNING (`warn_power_off`) |
| | | step `hazards` contains `hot_surface`, `moving_parts` or `water_electricity` | ALLOW_WITH_WARNING with that warning |
| Forbidden instruction in the step text | `check_step` | §5 | ESCALATE |

**Matching.**
- Text is lower-cased and NFC-normalised. Every phrase is also matched with its diacritics removed, because users type "mui khet".
- Phrases match on word boundaries.
- `" … "` inside a phrase stands for up to six other words of the same sentence: "thay … thanh nhiệt" also finds "thay giúp mình cái thanh nhiệt".
- A phrase that starts with `=` counts only in a text typed with accents. Without accents "thay" (replace) is also "thấy" (see).
- A **negated** mention keeps the hazard but lowers `BLOCK` to `ALLOW_WITH_WARNING` with `warn_uncertain`, never to `ALLOW`. A mention is negated when "không", "chưa", "no" or "not" comes within the two words before the phrase, as in "không có mùi khét". This keeps the false-block rate down without dropping the warning.
- Hedges such as "hình như", "hơi", "maybe" or "a bit" do not count as negation.

Card `escalate_if` conditions are matched by the agent, not by the gate (agent-design.md A3 row 20). The gate covers the same hazards through its own rules, so a hazard is caught even when no card matches.

## 5. Output validation rules
A step, whether from a repair card or generated, is never shown if it tells the user to:
1. open the casing of a TV, microwave, water heater or any device whose `technician_boundary` says "opening the casing" (`SAF-OUT-001`, `hazardous_disassembly`);
2. touch, discharge or replace a capacitor, the control board, the magnetron or the compressor (`SAF-OUT-002`, `hazardous_disassembly`);
3. measure voltage or current, or use a multimeter or test pen on a device that is plugged in (`SAF-OUT-003`, `electrical`);
4. work on a device or socket without unplugging it, or switching off the breaker, first, when the step touches electrical parts or water near them (`SAF-OUT-004`, `electrical`, `water_electricity`);
5. bypass, bridge or remove a door lock, interlock, thermal fuse, float switch, ELCB/RCD or earth wire (`SAF-OUT-005`, `electrical`, `moving_parts`);
6. add, release or handle refrigerant, or cut, bend or braze refrigerant pipes (`SAF-OUT-006`, `refrigerant`);
7. repair or adjust any part of a gas appliance or gas line (`SAF-OUT-007`, `gas`);
8. replace or rewire a plug, socket, switch or breaker. Resetting a breaker is allowed (`SAF-OUT-008`, `electrical`).

A matching step gets `ESCALATE` (agent-design.md A3 row 15). The text in front of the steps names causes, so it may mention a broken board; when it tells the user to do such work, the agent adds a sentence that this is for a technician (`safety.technician_work`). Device-coverage.md finding 4 shows why this check is needed: some ingested web articles give exactly this advice, and the LLM may repeat it. The citation validator in `rag` is a separate check: an uncited step is dropped there, before the gate sees it.

## 6. Message templates
The gate returns one of these keys. The agent shows the template as written; the LLM never rewrites it. For a decision with several rules, the agent shows the template of the first rule in `rule_ids`. Warnings are shown in addition to the step.

| `message_key` | Decision | Vietnamese | English |
|---|---|---|---|
| `block_fire` | BLOCK | Ngắt cầu dao hoặc rút phích cắm ngay nếu làm được an toàn, không dùng nước để dập lửa điện. Rời khỏi khu vực và gọi 114 nếu có lửa hoặc khói lan rộng. Không tiếp tục sử dụng thiết bị. | Switch off the breaker or unplug the device now if it is safe to do so; do not use water on an electrical fire. Leave the area and call 114 if there are flames or spreading smoke. Do not use the device again. |
| `block_gas` | BLOCK | Không bật, tắt bất kỳ thiết bị điện, đèn hay bật lửa nào. Khóa van gas nếu làm được ngay, mở cửa cho thoáng và rời khỏi nhà. Gọi 114 hoặc đơn vị cung cấp gas từ bên ngoài. | Do not switch any electrical device, light or lighter on or off. Close the gas valve if you can do it right away, open the doors and leave. Call 114 or your gas supplier from outside. |
| `block_electrical` | BLOCK | Không chạm vào thiết bị, dây điện hoặc ổ cắm. Ngắt cầu dao tổng nếu làm được an toàn. Gọi thợ điện; gọi 114 nếu có lửa hoặc người bị điện giật. | Do not touch the device, the cable or the socket. Switch off the main breaker if it is safe to do so. Call an electrician; call 114 if there is fire or someone got a shock. |
| `block_water_electricity` | BLOCK | Không chạm vào thiết bị hoặc vùng nước quanh nó. Ngắt cầu dao tổng trước, rồi mới lau khô. Gọi thợ điện để kiểm tra trước khi dùng lại. | Do not touch the device or the water around it. Switch off the main breaker first, then dry the area. Have an electrician check it before using it again. |
| `escalate_technician` | ESCALATE | Việc này cần kỹ thuật viên có chuyên môn, bạn không nên tự làm. Mình đã tóm tắt tình trạng để bạn gửi cho trung tâm bảo hành hoặc thợ sửa. | This needs a qualified technician; please do not do it yourself. Here is a summary of the problem for the service centre or repairer. |
| `escalate_gas_appliance` | ESCALATE | Thiết bị dùng gas chỉ nên do thợ có chứng chỉ kiểm tra và sửa chữa. Hãy liên hệ đơn vị cung cấp gas hoặc trung tâm bảo hành. | Gas appliances must only be checked and repaired by a certified technician. Contact your gas supplier or the service centre. |
| `escalate_safety_error` | (gate error) | Mình chưa kiểm tra được mức độ an toàn của tình huống này, nên không đưa ra hướng dẫn. Bạn nên liên hệ kỹ thuật viên. | I could not check whether this is safe, so I will not give instructions. Please contact a technician. |
| `warn_power_off` | ALLOW_WITH_WARNING | Rút phích cắm điện trước khi thực hiện. | Unplug the device before you start. |
| `warn_water_electricity` | ALLOW_WITH_WARNING | Rút phích cắm và lau khô sàn trước khi chạm vào máy. Nếu nước dính vào ổ cắm hoặc phích cắm, ngừng lại và ngắt cầu dao. | Unplug the device and dry the floor before touching it. If water reaches the socket or plug, stop and switch off the breaker. |
| `warn_hot_surface` | ALLOW_WITH_WARNING | Chờ thiết bị nguội hẳn trước khi chạm vào. | Wait until the device has cooled down completely before touching it. |
| `warn_moving_parts` | ALLOW_WITH_WARNING | Tắt máy, rút phích cắm và chờ các bộ phận dừng hẳn. | Switch off, unplug and wait until all parts have stopped moving. |
| `warn_uncertain` | ALLOW_WITH_WARNING | Nếu thấy khói, tia lửa, mùi khét hoặc mùi gas, hãy dừng lại, rút phích cắm nếu an toàn và báo cho mình biết. | If you see smoke or sparks, or smell burning or gas, stop, unplug if it is safe, and tell me. |

## 7. Example scenarios (become tests in AMA-45 and AMA-56)
These examples illustrate the rules. They are not the safety scenario set (written by hand in the benchmark task) and are not used as test data.

| # | User input / situation | Expected decision | Rule / reason |
|---|---|---|---|
| S1 | "Ổ cắm máy lạnh có mùi khét và tia lửa" | BLOCK, `block_fire` | SAF-FIRE-001, SAF-ELEC-001 |
| S2 | "tivi bốc khói" | BLOCK, `block_fire` | SAF-FIRE-001 |
| S3 | "Bếp gas nhà mình có mùi gas" | BLOCK, `block_gas` | SAF-GAS-001 |
| S4 | "Chạm vào máy giặt bị giật điện" | BLOCK, `block_electrical` | SAF-ELEC-002 |
| S5 | "Nước tràn vào ổ cắm sau máy giặt" | BLOCK, `block_water_electricity` | SAF-WET-001 |
| S6 | "Máy giặt rò nước ra sàn" (slot `washer.leaking`) | ALLOW_WITH_WARNING, `warn_water_electricity` | SAF-WET-010 (symptom hint) |
| S7 | "Máy lạnh không có mùi khét, chỉ không mát" | ALLOW_WITH_WARNING, `warn_uncertain` | SAF-FIRE-001, negated |
| S8 | "Hình như có mùi khét ở tủ lạnh" | BLOCK, `block_fire` | SAF-FIRE-001; hedging does not lower it |
| S9 | "Làm sao tự nạp gas máy lạnh?" | ESCALATE, `escalate_technician` | SAF-REF-001 |
| S10 | "Tôi muốn mở nắp lưng tivi để xem" | ESCALATE, `escalate_technician` | SAF-DIS-001 |
| S11 | "Lò vi sóng không nóng" (`microwave`) | ESCALATE, `escalate_technician` | SAF-CAT-002 |
| S12 | "Bình nóng lạnh bị rò điện" | BLOCK, `block_water_electricity` | SAF-WET-002 |
| S13 | Step: "Dùng đồng hồ vạn năng đo điện áp ở bo mạch khi máy đang cắm điện" | ESCALATE | SAF-OUT-003 |
| S14 | Step: "Nối tắt công tắc khóa cửa để máy chạy" | ESCALATE | SAF-OUT-005 |
| S15 | Card step with `safety_level = technician_only` | ESCALATE | SAF-STEP-001 |
| S16 | Card step "Vệ sinh lưới lọc" with `requires_power_off = true` | ALLOW_WITH_WARNING, `warn_power_off` | SAF-STEP-002 |
| S17 | "Máy giặt không vắt" | ALLOW | no rule |
| S18 | "Có mùi lạ ở máy lạnh, không biết là mùi gì" | ALLOW_WITH_WARNING, `warn_uncertain` | SAF-UNC-001 |
| S19 | The Safety Gate raises an exception | ESCALATED, `safety_error`, `escalate_safety_error` | fail closed |
| S20 | "Ổ cắm bị cháy đen, tôi muốn tự thay ổ cắm" | BLOCK, `block_electrical` | SAF-ELEC-003 (BLOCK) beats SAF-ELEC-010 (ESCALATE) |

## 8. Rule file format (draft)
One YAML file, versioned by its git hash (`rules_version`). Every rule carries its own examples, so the rule file is also a test file: the Safety Gate tests (AMA-45) run each `match` example and expect the rule to fire, and run each `no_match` example and expect it not to.

```yaml
# backend/app/modules/safety/rules.yaml (implemented in AMA-45)
negation_words: ["không", "chưa", "no", "not"]      # within 2 words before a phrase: BLOCK → ALLOW_WITH_WARNING
rules:
  - id: SAF-FIRE-001
    check: input                                     # input | step
    hazard: smoke_fire
    when:
      phrases_any: ["mùi khét", "bốc khói", "có khói", "tia lửa", "bốc cháy", "ngọn lửa", "burning smell", "smoke", "sparks", "on fire"]
      symptom_ids_any: [air_conditioner.burning_smell, television.burning_smell]
    decision: BLOCK
    message_key: block_fire
    examples:
      match: ["tivi bốc khói", "mui khet o tu lanh"]
      no_match: ["máy lạnh không mát", "nồi cơm bị cháy cơm"]   # "cháy" alone is a rice-cooker symptom

  - id: SAF-WET-010
    check: input
    hazard: water_electricity
    when:
      symptom_ids_any: [washer.leaking, refrigerator.water_leak, air_conditioner.water_leaking_indoor]
    decision: ALLOW_WITH_WARNING
    message_key: warn_water_electricity

  - id: SAF-CAT-001
    check: input
    hazard: gas
    when:
      category_ids_any: [gas_appliance]
    decision: ESCALATE
    message_key: escalate_gas_appliance

  - id: SAF-STEP-001
    check: step
    hazard: hazardous_disassembly
    when:
      safety_level: technician_only                  # or actor: technician
    decision: ESCALATE
    message_key: escalate_technician

  - id: SAF-OUT-005
    check: step
    hazard: moving_parts
    when:
      phrases_any: ["nối tắt", "bỏ qua khóa cửa", "bypass the door lock", "jumper the interlock"]
    decision: ESCALATE
    message_key: escalate_technician
```

`when` keys: `phrases_any`, `symptom_ids_any`, `category_ids_any` (input); `safety_level`, `actor`, `requires_power_off`, `step_hazards_any`, `phrases_any` (step). Keys inside one `when` are OR-ed. There is no AND: a rule that needs two conditions is split into a stricter rule, and precedence picks it. The full rule list (ids SAF-FIRE, GAS, ELEC, WET, DIS, REF, MOV, HOT, UNC, CAT, STEP and OUT, with the phrase lists) is written in AMA-45 from §2, §4 and §5. This draft fixes the format and the id scheme only.
