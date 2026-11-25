# Requirements & MVP Scope

- **Jira:** AMA-20 · **Owner:** Member 3 (lead), whole team contributes · **Status:** Draft
- **Reviewers:** all three members must approve this document.

> Fill each section, then delete the `> TODO` lines. Keep it short and testable.

## 1. Problem statement
> TODO: Who has the problem, what goes wrong today, why an evidence-grounded assistant helps.

## 2. Goals and non-goals
| Goals | Non-goals (MVP) |
|---|---|
| > TODO | > TODO (e.g. no LLM fine-tuning, no multi-agent system, no mobile app) |

## 2a. Research focus and research questions
This is an **Information Retrieval** course project. The academic contribution is the retrieval pipeline, the interactive (agentic) retrieval loop and their IR-style evaluation. OCR, UI and deployment support the demo but are kept lean.

| RQ | Question | Compared systems | Main metrics |
|---|---|---|---|
| RQ1 | Is lexical, dense or hybrid retrieval best for Vietnamese queries over technical manuals? | BM25 / TF-IDF vs dense vs hybrid (RRF) | nDCG@10, Recall@k, MRR, MAP |
| RQ2 | How much does query understanding help? | with / without metadata filtering, query rewriting, cross-lingual handling | nDCG@10, Recall@k |
| RQ3 | Does cross-encoder reranking improve early precision? | with / without reranker | nDCG@10, MRR, P@5, latency |
| RQ4 | How does chunking affect error-code and symptom queries? | fixed-size vs section-based vs error-table-preserving | Recall@k, nDCG@10 |
| RQ5 | Does interactive (clarifying, corrective) retrieval beat single-shot RAG? | single-shot RAG vs FSM-controlled interactive agent | task success, turns, nDCG@10 of final retrieval |
| RQ6 | Are answers grounded, correctly cited, and do they abstain when evidence is missing? | RAG variants | groundedness, citation precision/recall, abstention accuracy |
| RQ7 | Does a multi-source corpus (manuals + official support articles + iFixit + curated repair cards) retrieve better than manuals only, especially for symptom queries without error codes? | manuals only vs multi-source (YouTube videos only if approved) | nDCG@10, Recall@k on symptom queries |

**Diagnosis is symptom-first:** many devices show no error code, so the system must work from the user's free-text description. Knowledge comes from multiple sources (see AMA-10, AMA-23, AMA-33); YouTube videos are pending a team decision.

> TODO: confirm or trim the RQs with the team. Comparisons use paired significance tests (see the evaluation plan, AMA-19, and the test collection, AMA-62).

## 3. Users and personas
> TODO: 2–3 personas (e.g. home user, technician) with their main need.

## 4. MVP scope
### In scope
> TODO
### Out of scope
> TODO

## 5. MVP device coverage
See [device-coverage.md](device-coverage.md) (AMA-10). Summarise the final selection here in 2–3 lines once AMA-10 is merged.

## 6. Functional requirements
| ID | Requirement | Priority (Must/Should/Could) | Epic |
|---|---|---|---|
| FR-01 | > TODO e.g. User can identify a device by brand/model or photo | Must | AMA-4 / AMA-7 |
| FR-02 | > TODO | | |

## 7. Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-01 | Safety | > TODO e.g. hazardous cases are blocked or escalated independently of the LLM |
| NFR-02 | Grounding | > TODO every technical claim cites a source document |
| NFR-03 | Language | > TODO Vietnamese UI/questions; mostly English manuals |
| NFR-04 | Privacy | > TODO |
| NFR-05 | Reproducibility | > TODO |
| NFR-06 | Performance | > TODO target response time for one diagnostic turn |

## 8. Assumptions and constraints
- LLM provider not final; Groq API is the initial candidate behind a provider-agnostic adapter.
- No model fine-tuning in the initial version.
- 3-person team; Docker Compose deployment; no Kubernetes or microservices.
- > TODO

## 9. Risks
| Risk | Impact | Mitigation |
|---|---|---|
| Few official documents for chosen devices | High | Choose devices by document availability (AMA-10) |
| > TODO | | |

## 10. Open questions
- > TODO

## Approval
- [ ] Member 1  - [ ] Member 2  - [ ] Member 3
