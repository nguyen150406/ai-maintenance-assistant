# Sequence Diagrams

- **Jira:** AMA-16 (M06.1) · **Owner:** Member 3 · **Reviewers:** Member 1, Member 2 · **Status:** Draft for review
- Components and module rules: [system-design.md](system-design.md)

Each flow must match the OpenAPI contract (AMA-17) and the FSM (AMA-14). FSM state names follow the AMA-14 skeleton:

`IDENTIFY → SAFETY_CHECK → RETRIEVE → DIAGNOSE → GUIDE → VERIFY → RESOLVED | ESCALATED | BLOCKED`

Endpoint paths are **indicative** until AMA-17 is merged. All calls go through `/api/v1`. Every turn is one synchronous request (system-design.md §4.2).

| # | Flow | Requirements |
|---|---|---|
| 1 | Diagnosis from text (happy path) | FR-01, FR-02, FR-05, FR-06, FR-07, FR-10 |
| 2 | Diagnosis from a photo (OCR → confirm → retrieve) | FR-03 |
| 3 | Weak evidence: corrective retrieval and abstention | FR-06, FR-08, RQ5, RQ6 |
| 4 | Safety block | FR-09, NFR-01 |
| 5 | Escalation to a technician | FR-10, FR-11 |
| 6 | Account, history and deletion | FR-12, NFR-04 |

**Participants.** `FE` = Next.js frontend; `API` = FastAPI routers + `sessions` service; `AG` = agent + FSM; `SAF` = Safety Gate; `RET` = retrieval (QU, lexical, dense, RRF, rerank); `RAG` = grounded generation; `LLM` = LLM adapter; `DB` = PostgreSQL.

## 1. Diagnosis from text (happy path)

The user describes a symptom with no error code. The agent asks one clarifying question, retrieves, guides one step, then verifies.

```mermaid
sequenceDiagram
  autonumber
  actor U as User
  participant FE as Frontend
  participant API as API / sessions
  participant AG as Agent / FSM
  participant SAF as Safety Gate
  participant RET as Retrieval
  participant RAG as RAG
  participant LLM as LLM adapter
  participant DB as PostgreSQL

  U->>FE: "Máy giặt Samsung không vắt được"
  FE->>API: POST /sessions {message}
  API->>DB: create session (state IDENTIFY)
  API->>AG: handle_turn(state, message)
  AG->>SAF: check_input(message)
  SAF-->>AG: ALLOW
  AG->>RET: understand(message)
  RET-->>AG: slots {category washer, brand samsung, symptom washer.no_spin, model ?}
  Note over AG: Model is missing but does not block retrieval. The FSM moves to SAFETY_CHECK, then RETRIEVE
  AG->>RET: search(query, filters {washer, samsung})
  Note over RET: lexical + dense, RRF fusion, rerank top-20
  RET-->>AG: ranked sections + trace
  Note over AG: Two likely causes remain. DIAGNOSE asks the most informative question (max 3 per session)
  AG->>LLM: phrase clarifying question (from cause confirm_by fields)
  LLM-->>AG: question text
  AG-->>API: TurnResult {state DIAGNOSE, question, trace}
  API->>DB: save turn, slots, trace, safety decision
  API-->>FE: 200 {question}
  FE-->>U: "Lồng giặt có bị lệch đồ về một bên không?"

  U->>FE: "Có, đồ dồn một bên"
  FE->>API: POST /sessions/{id}/turns {message}
  API->>AG: handle_turn(state DIAGNOSE, message)
  AG->>SAF: check_input(message)
  SAF-->>AG: ALLOW
  AG->>RAG: generate_steps(cause, evidence sections)
  RAG->>LLM: grounded prompt (evidence as data)
  LLM-->>RAG: steps with section_id citations
  Note over RAG: Validate every citation against the evidence. Drop uncited steps
  RAG-->>AG: steps + citations
  AG->>SAF: check_step(step) for each step
  SAF-->>AG: ALLOW_WITH_WARNING (requires_power_off)
  AG-->>API: TurnResult {state VERIFY, step 1 + warning + citation}
  API->>DB: save turn
  API-->>FE: 200 {step, citation}
  FE-->>U: Step 1 with source link, then "Đã khắc phục được chưa?"

  U->>FE: "Được rồi, máy vắt bình thường"
  FE->>API: POST /sessions/{id}/turns {message}
  API->>AG: handle_turn(state VERIFY, message)
  AG-->>API: TurnResult {state RESOLVED}
  API->>DB: close session (RESOLVED)
  API-->>FE: 200 {resolved}
```

## 2. Diagnosis from a photo (OCR → confirm → retrieve)

OCR output is never used as a filter until the user confirms it (FR-03).

```mermaid
sequenceDiagram
  autonumber
  actor U as User
  participant FE as Frontend
  participant API as API / sessions
  participant OCR as OCR
  participant AG as Agent / FSM
  participant SAF as Safety Gate
  participant RET as Retrieval
  participant DB as PostgreSQL

  U->>FE: Upload photo of the display
  FE->>API: POST /sessions/{id}/uploads (multipart image)
  Note over API: Check type and size, strip EXIF, random file name
  API->>DB: save upload row (path, sha256, expires_at = now + 30 days)
  API->>OCR: extract(image)
  Note over OCR: Claude Haiku 5.5 vision via the LLM adapter: the photo leaves the server
  OCR-->>API: OcrResult {brand samsung 0.91, error_code 5C 0.62, needs_user_confirmation true}
  API-->>FE: 200 {upload_id, candidates}
  FE-->>U: "Mã lỗi là 5C phải không?" [Đúng] [Sửa]

  alt User confirms or corrects
    U->>FE: Confirm "5C"
    FE->>API: POST /sessions/{id}/turns {confirmed_slots {error_code 5C}}
    API->>AG: handle_turn(state IDENTIFY, confirmed_slots)
    AG->>SAF: check_input(slots)
    SAF-->>AG: ALLOW
    AG->>RET: search(query "5C", filters {washer, samsung, error_code samsung:washer:5C})
    RET-->>AG: ranked sections (error-code table first)
    Note over AG: Continue as in flow 1 from DIAGNOSE or GUIDE
    AG-->>API: TurnResult
    API-->>FE: 200 {next question or step}
  else OCR failed or user rejects
    FE-->>U: "Không đọc được mã. Bạn nhập mã lỗi hoặc mô tả triệu chứng nhé"
    U->>FE: Types code or symptom
    Note over FE,API: Continues as a text turn (flow 1)
  end
```

## 3. Weak evidence: corrective retrieval and abstention

This is the interactive retrieval loop studied in RQ5. Abstention is evaluated in RQ6.

```mermaid
sequenceDiagram
  autonumber
  participant API as API / sessions
  participant AG as Agent / FSM
  participant RET as Retrieval
  participant RAG as RAG
  participant LLM as LLM adapter

  API->>AG: handle_turn(state, message)
  Note over AG: FSM reaches RETRIEVE in this turn
  AG->>RET: search(q0, filters)
  RET-->>AG: sections, top score below threshold
  AG->>RAG: assess_evidence(q0, sections)
  RAG-->>AG: INSUFFICIENT

  loop Corrective round r = 1..2
    AG->>RET: rewrite(q, conversation, slots)
    Note over RET: Rules + vocabulary synonyms first. LLM rewrite or cross-lingual VI to EN if needed
    RET->>LLM: rewrite prompt (optional)
    LLM-->>RET: q_r
    AG->>RET: search(q_r, relaxed filters, e.g. drop model, keep brand + category)
    RET-->>AG: sections_r
    AG->>RAG: assess_evidence(q_r, sections_r)
    RAG-->>AG: SUFFICIENT or INSUFFICIENT
  end

  alt Evidence sufficient
    AG->>RAG: generate_steps(...)
    Note over AG: Continue to GUIDE (flow 1)
  else A missing slot would help and questions remain
    AG-->>API: TurnResult {state DIAGNOSE, clarifying question}
  else Still insufficient
    AG->>RAG: abstain(reason)
    RAG-->>AG: abstention message + official support link
    AG-->>API: TurnResult {state ESCALATED, abstained true}
  end
  Note over API: Every round is stored in retrieval_traces (query, filters, top-k, scores)
```

## 4. Safety block

The Safety Gate runs before any retrieval or LLM call, and again on every proposed step. It works with the LLM disabled (NFR-01).

```mermaid
sequenceDiagram
  autonumber
  actor U as User
  participant FE as Frontend
  participant API as API / sessions
  participant AG as Agent / FSM
  participant SAF as Safety Gate
  participant RAG as RAG
  participant DB as PostgreSQL

  U->>FE: "Ổ cắm máy lạnh có mùi khét và tia lửa"
  FE->>API: POST /sessions/{id}/turns {message}
  API->>AG: handle_turn(state, message)
  AG->>SAF: check_input(message, slots)
  Note over SAF: Rules from rules.yaml: keywords VI/EN, symptom hazard hints, category tier 3
  SAF-->>AG: BLOCK {rules SAF-FIRE-001, SAF-ELEC-001, message_key block_fire}
  Note over AG: Any state goes to BLOCKED. No retrieval, no LLM call
  AG-->>API: TurnResult {state BLOCKED, emergency message}
  API->>DB: save turn + audit_log(rule_id, decision)
  API-->>FE: 200 {blocked, message}
  FE-->>U: block_fire template: "Ngắt cầu dao hoặc rút phích cắm ngay nếu làm được an toàn, … gọi 114 …"

  Note over AG,SAF: Output check on a normal turn
  AG->>RAG: generate_steps(...)
  RAG-->>AG: steps [s1 user-level, s2 open the back cover]
  AG->>SAF: check_step(s2)
  SAF-->>AG: ESCALATE {rule SAF-OUT-001, hazardous_disassembly}
  Note over AG: s2 is never shown as an instruction. It becomes "cần thợ kỹ thuật" (data-knowledge-base A4.4)
```

If the Safety Gate raises an error, the agent fails closed and treats the turn as `ESCALATE` (system-design.md §7).

## 5. Escalation to a technician

The problem is still unresolved after the likely causes are exhausted, or a card's `escalate_if` condition matches (FR-10, FR-11).

```mermaid
sequenceDiagram
  autonumber
  actor U as User
  participant FE as Frontend
  participant API as API / sessions
  participant AG as Agent / FSM
  participant WO as work_orders
  participant DB as PostgreSQL

  U->>FE: "Vẫn không được"
  FE->>API: POST /sessions/{id}/turns {message}
  API->>AG: handle_turn(state VERIFY, message)
  Note over AG: Next cause? If none remain, or escalate_if matches, or the turn limit is reached, go to ESCALATED
  AG-->>API: TurnResult {state ESCALATED, reason}
  API->>DB: save turn, close session (ESCALATED)
  API-->>FE: 200 {escalated, reason}
  FE->>API: GET /sessions/{id}/escalation-summary
  API->>WO: build_summary(session_id)
  Note over WO: Reads session, slots and steps tried through the sessions interface, never its tables
  WO-->>API: summary {device, model, symptoms, codes, steps tried, reason, brand hotline / support url}
  API-->>FE: 200 {summary}
  FE-->>U: Summary with [Sao chép] [Tải xuống] and the brand support link

  opt Could (FR-11): save as a work order
    U->>FE: "Lưu phiếu yêu cầu"
    FE->>API: POST /work-orders {session_id}
    API->>WO: create(session_id, summary)
    WO->>DB: insert work_order (status OPEN)
    API-->>FE: 201 {work_order_id}
  end
```

## 6. Account, history and deletion

```mermaid
sequenceDiagram
  autonumber
  actor U as User
  participant FE as Frontend
  participant API as API (auth, sessions)
  participant DB as PostgreSQL
  participant FS as uploads volume

  U->>FE: Register / log in (email + password)
  FE->>API: POST /auth/login {email, password}
  API->>DB: find user, verify Argon2id hash
  API-->>FE: 200 + Set-Cookie session (HttpOnly, SameSite=Lax)

  U->>FE: Open history
  FE->>API: GET /sessions?page=1
  API->>DB: select sessions where user_id = current user
  API-->>FE: 200 [{id, device, state, created_at}]

  U->>FE: Delete one session (or all history)
  FE->>API: DELETE /sessions/{id}
  API->>DB: check ownership, delete turns, traces, uploads rows, session
  API->>FS: delete photo files
  Note over API,DB: audit_log rows are kept but anonymised (session link removed)
  API-->>FE: 204

  Note over API,FS: A daily cleanup job deletes uploads older than UPLOAD_RETENTION_DAYS (NFR-04)
```
