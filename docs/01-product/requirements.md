# Requirements & MVP Scope

- **Jira:** AMA-20 · **Owner:** Member 3 (lead), whole team contributes · **Status:** Draft — pending team approval
- **Reviewers:** all three members must approve this document.
- **Related:** [device-coverage.md](device-coverage.md) (AMA-10), evaluation protocol (AMA-19), safety policy (AMA-15), diagnostic FSM (AMA-14), architecture (AMA-16).

Priorities use MoSCoW: **Must** = required for the MVP demo and evaluation, **Should** = planned but can slip, **Could** = only if time allows.

## 1. Problem statement
When a household appliance in Vietnam misbehaves, for example a washing machine that will not spin or an air conditioner that blows warm air, the owner usually has three options:
- search the web and get fragmented, sometimes contradictory or unsafe advice;
- dig through an English manual that may not match their model;
- call a technician for a problem they could have fixed in five minutes.

Many devices show **no error code**, so the owner can only describe symptoms in their own words.

The AI Maintenance Assistant takes a free-text Vietnamese description, optionally with a photo of the display or model label. It then:
- asks the few questions needed to narrow the cause;
- retrieves evidence from official manuals, official support articles and other vetted sources;
- guides the user through **safe, user-level** fixes, each step with a citation;
- stops and hands over to a technician when the problem is hazardous or unresolved.

## 2. Goals and non-goals
| Goals | Non-goals (MVP) |
|---|---|
| G1. Diagnose common faults of household appliances from free-text symptom descriptions, with or without error codes | No LLM or embedding fine-tuning |
| G2. Every technical step is grounded in a cited source; abstain when evidence is missing | No multi-agent system; a single FSM-controlled agent |
| G3. Hazardous situations are blocked or escalated by a deterministic Safety Gate that does not depend on the LLM | No guidance that requires opening a device casing, touching mains wiring, refrigerant or gas |
| G4. Run IR-style experiments (RQ1–RQ7) that are reproducible from committed configs | No mobile app, voice input or real-time video |
| G5. A working web demo for the Tier 1 devices in [device-coverage.md](device-coverage.md) | No spare-parts ordering, payment or technician marketplace |
| | No YouTube video sources until the team decides (pending) |

## 2a. Research focus and research questions
This is an **Information Retrieval** course project. The academic contribution is three things: the retrieval pipeline, the interactive (agentic) retrieval loop, and their IR-style evaluation. OCR, UI and deployment support the demo but are kept lean.

| RQ | Question | Compared systems | Main metrics | Layer owner |
|---|---|---|---|---|
| RQ1 | Is lexical, dense or hybrid retrieval best for Vietnamese queries over technical manuals? | BM25 / TF-IDF vs dense vs hybrid (RRF) | nDCG@10, Recall@k, MRR, MAP | M1 (lexical), M2 (dense), M3 (fusion) |
| RQ2 | How much does query understanding help? | with / without metadata filtering, query rewriting, cross-lingual handling | nDCG@10, Recall@k | M3 |
| RQ3 | Does cross-encoder reranking improve early precision? | with / without reranker | nDCG@10, MRR, P@5, latency | M2 |
| RQ4 | How does chunking affect error-code and symptom queries? | fixed-size vs section-based vs error-table-preserving | Recall@k, nDCG@10 | M1 |
| RQ5 | Does interactive (clarifying, corrective) retrieval beat single-shot RAG? | single-shot RAG vs FSM-controlled interactive agent | task success, turns, nDCG@10 of final retrieval | M2 |
| RQ6 | Are answers grounded, correctly cited, and do they abstain when evidence is missing? | RAG variants | groundedness, citation precision/recall, abstention accuracy | M3 |
| RQ7 | Does a multi-source corpus (manuals + official support articles + iFixit + curated repair cards) retrieve better than manuals only, especially for symptom queries without error codes? | manuals only vs multi-source (YouTube videos only if approved) | nDCG@10, Recall@k on symptom queries | ALL |

**Diagnosis is symptom-first.** Many devices show no error code, so the system must work from the user's free-text description. Knowledge comes from multiple sources (see AMA-10, AMA-23, AMA-33). YouTube videos are pending a team decision.

All seven RQs are kept: each pipeline layer owner has at least one RQ. Comparisons use paired significance tests (see the evaluation plan, AMA-19, and the test collection, AMA-62).

## 3. Users and personas
| Persona | Role | Situation | Main need |
|---|---|---|---|
| **Chị Lan**, 38, office worker | **Primary**: home user, no technical skills | Washing machine stops mid-cycle and beeps; no clear error code | Know whether she can fix it herself, safely, in simple Vietnamese steps |
| **Minh**, 21, student renting a room | **Primary**: home user, comfortable with apps, reads some English | Air conditioner runs but does not cool; display shows "U4" | A quick answer that matches his exact model, with a source he can check |
| **Anh Hùng**, technician | **Secondary**: receives escalations, does not use the app directly | Gets called after the user has already tried things | A short summary: device, model, symptoms, codes, steps already tried, why it was escalated |

## 4. MVP scope
### In scope
- Web application in Vietnamese with simple accounts (email + password) and per-user diagnosis history.
- Free-text symptom input. Brand, model and error code are optional, and the system asks for them when needed.
- Optional photo of the error display or model label (OCR, kept lean), and the user confirms the extracted value.
- Multi-source knowledge base for the Tier 1 and Tier 2 devices in [device-coverage.md](device-coverage.md). Sources are tagged with `source_type` and `trust_level`.
- Retrieval pipeline: lexical, dense, hybrid fusion, reranking and query understanding, with metadata filtering by device and model.
- FSM-controlled interactive diagnosis: clarifying questions, conversational query rewriting, corrective retrieval (at most 2 rounds), verification of the outcome.
- Grounded answers with citations; abstention when evidence is insufficient.
- Deterministic Safety Gate and escalation summary with an official support link or hotline.
- IR test collection, evaluation harness and experiments for RQ1–RQ7.
- Docker Compose development setup and CI.

### Out of scope
- Everything listed under non-goals (section 2).
- Gas appliances, mains wiring and other Tier 3 categories beyond safety and escalation responses.
- Technician-level repair guidance (opening casings, replacing boards, compressors or motors).
- Social login (Google, Facebook), email verification, password reset by email, roles and admin UI.
- Persistent work orders with status tracking (Could, see FR-11).
- Public production deployment; a demo environment is optional (AMA-59).

## 5. MVP device coverage
Full rationale in [device-coverage.md](device-coverage.md) (AMA-10).
- **Tier 1 (deep):** washing machine, air conditioner, refrigerator, television.
- **Tier 2 (broad):** RO water purifier, robot vacuum, induction/infrared cooktop, rice cooker/air fryer, electric fan, electric water heater.
- **Tier 3 (safety and escalation only):** light bulbs, switches, sockets, circuit breakers, microwave oven internals, gas appliances.

## 6. Functional requirements
| ID | Requirement | Priority | Epic (main tasks) |
|---|---|---|---|
| FR-01 | The user describes a problem in Vietnamese free text (symptoms), optionally adding brand, model or error code. | Must | AMA-7 (AMA-38), AMA-5 |
| FR-02 | The system extracts device category, brand, model and error code from the text and asks for a missing slot when it blocks retrieval. | Must | AMA-5 (AMA-66), AMA-6 (AMA-50) |
| FR-03 | The user can upload a photo of the error display or model label. The system extracts the code or model with a confidence value, and the user confirms or corrects it before it is used. | Should | AMA-4 (AMA-12, AMA-36, AMA-41) |
| FR-04 | Source documents are registered with `source_type`, `trust_level`, licence and device metadata, then ingested, chunked, indexed and validated. | Must | AMA-2 (AMA-23, AMA-33), AMA-3 (AMA-25, AMA-35, AMA-39, AMA-40) |
| FR-05 | The system retrieves relevant passages from the multi-source knowledge base, filtered to the identified device and compatible models. | Must | AMA-5 (AMA-42, AMA-65, AMA-49, AMA-67) |
| FR-06 | The system runs an interactive diagnosis: asks clarifying questions (at most 3 per session), rewrites the query from the conversation, and re-retrieves when evidence is weak (at most 2 corrective rounds). | Must | AMA-6 (AMA-14, AMA-46, AMA-50) |
| FR-07 | The system gives step-by-step guidance limited to the user-level actions allowed for that device in device-coverage.md. Every technical step cites at least one source (title, section or page, link). | Must | AMA-5 (AMA-43) |
| FR-08 | When evidence is insufficient or conflicting, the system asks for more information or abstains instead of inventing steps. | Must | AMA-5 (AMA-44) |
| FR-09 | The Safety Gate checks every user turn and every proposed step. Hazardous cases are blocked or escalated, independently of the LLM. | Must | AMA-6 (AMA-15, AMA-45) |
| FR-10 | After guidance, the system asks whether the problem is solved. It then marks the session resolved, tries the next likely cause, or escalates. | Must | AMA-6 (AMA-46) |
| FR-11 | On escalation, the system produces a summary (device, model, symptoms, codes, steps tried, reason) that the user can copy or download, plus the brand's official support link or hotline. Saving it as a work order with status is Could. | Should (summary) / Could (work order) | AMA-6 (AMA-47), AMA-7 |
| FR-12 | Users register and log in with email and password, see a list of their past diagnosis sessions, and can delete their history. | Must | AMA-7 (AMA-17, AMA-18, AMA-28, AMA-52) |
| FR-13 | The LLM is called through a provider-agnostic adapter (Claude Haiku 5.5, chosen 2026-12-18), so the provider can change without touching other modules. | Must | AMA-7 (AMA-29) |
| FR-14 | The evaluation harness runs every RQ experiment from a committed config and writes TREC-format runs and result tables to `eval/results/`. | Must | AMA-8 (AMA-19, AMA-30, AMA-62, AMA-48) |
| FR-15 | A new developer can start the full stack with one Docker Compose command, and CI checks every PR. | Must | AMA-9 (AMA-31, AMA-32) |
| FR-16 | The user can rate an answer as helpful or not helpful. Ratings are stored for error analysis. | Could | AMA-7, AMA-8 (AMA-58) |

**Epic coverage check:**

| Epic | Requirements |
|---|---|
| AMA-2 | FR-04 |
| AMA-3 | FR-04 |
| AMA-4 | FR-03 |
| AMA-5 | FR-01, FR-02, FR-05, FR-07, FR-08 |
| AMA-6 | FR-02, FR-06, FR-09, FR-10, FR-11 |
| AMA-7 | FR-01, FR-11, FR-12, FR-13, FR-16 |
| AMA-8 | FR-14, FR-16 |
| AMA-9 | FR-15 |

## 7. Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-01 | Safety | The Safety Gate is rule-based and works with the LLM disabled. On the safety test set (AMA-56), every hazardous case is blocked or escalated (target recall 100%). Every block or escalate decision is logged with its triggering rule. |
| NFR-02 | Grounding | Every technical claim shown to the user cites a retrieved source. A step without a citation is not shown. Web articles with `trust_level` medium never override official sources when they conflict. |
| NFR-03 | Language | UI, questions and answers are in Vietnamese. Sources may be Vietnamese or English (cross-lingual retrieval). Error codes and model numbers are matched exactly. |
| NFR-04 | Privacy & security | Passwords are hashed (Argon2 or bcrypt). Only the email and diagnosis sessions are stored. Uploaded photos are deleted when the session is deleted or after 30 days. OCR sends the photo to the Anthropic API (Claude Haiku 5.5 vision, decided 2026-12-20), so the user is told before upload that the photo leaves the device. Users can delete their history. No secrets in the repository. Basic protection against common web risks (input validation, rate limiting on login), as defined in AMA-52. |
| NFR-05 | Reproducibility | Every reported number can be regenerated from committed configs, fixed seeds and versioned indexes. Results are stored under `eval/results/`. |
| NFR-06 | Performance | Retrieval (without LLM) p95 ≤ 2 s on a laptop CPU. One diagnostic turn including the LLM p95 ≤ 10 s with Claude Haiku 5.5. The LLM rerank of the top 20 in the current-best retrieval system (`k6-haiku-n20`) is outside the 2 s budget, by the owner's choice (2026-12-18). |
| NFR-07 | Copyright & licences | Raw manuals are not committed or redistributed. Answers show short excerpts with a link to the original. iFixit content (CC BY-NC-SA) is attributed. |
| NFR-08 | Maintainability | FastAPI modular monolith with module contracts in `contracts/`. LLM, embedding and OCR models are swappable behind adapters. |

## 8. Assumptions and constraints
- The LLM is Claude Haiku 5.5 (`claude-haiku-5-5`, Anthropic API, decided 2026-12-18) behind a provider-agnostic adapter. Groq was the initial candidate.
- No model fine-tuning in the initial version.
- 3-person team; Docker Compose deployment; no Kubernetes or microservices.
- Pretrained multilingual embedding and cross-encoder reranker models run locally on CPU (`intfloat/multilingual-e5-small`, mMiniLM). OCR (Haiku vision) and the final rerank of the top 20 use the LLM API.
- Most official manuals are in English; Vietnamese official content is uneven across brands (see device-coverage.md, findings).
- Test queries are written by the team, inspired by real forum questions, and labelled by at least two members (AMA-62). Dev labels come from Claude where no member judged the pair (evaluation plan 4.4, decided 2026-12-11).

## 9. Risks
| Risk | Impact | Mitigation |
|---|---|---|
| Few official documents for chosen devices | High | Devices chosen by document availability (AMA-10); multi-source corpus and curated repair cards (AMA-33) |
| Sources contradict each other, or web articles give unsafe DIY advice | High | `trust_level` ranking, official sources win; Safety Gate also screens ingested content |
| LLM hallucinates steps or citations | High | Citation-required generation, abstention rules (AMA-44), groundedness evaluation (RQ6) |
| LLM API rate limits, cost or provider change | Medium | Provider-agnostic adapter (AMA-29); cache LLM calls during evaluation |
| Qrels annotation takes longer than planned | Medium | Pooling from several systems, start labelling early, split work across all three members |
| Scope creep from accounts, OCR and UI features | Medium | Accounts kept minimal (section 4); OCR is Should; IR work takes priority |
| Vietnamese tokenisation and diacritics hurt lexical retrieval | Medium | Dedicated text processing task (AMA-64), evaluated in RQ1/RQ2 |

## 10. Open questions
- YouTube repair videos as a knowledge source: pending team decision.
- ~~Final LLM provider and model~~: Claude Haiku 5.5, decided 2026-12-18.
- ~~Embedding and reranker models (AMA-37, AMA-67)~~: `intfloat/multilingual-e5-small`; mMiniLM top 50, then Haiku rerank of the top 20 (current-best `k6-haiku-n20`).
- Demo hosting, if any (AMA-59).

## Approval
- [ ] Member 1  - [ ] Member 2  - [ ] Member 3
