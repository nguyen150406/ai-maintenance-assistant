# AI Maintenance Assistant — Product Backlog (v0.2, IR-focused)

> Status: **v0.2 — 58 Tasks in Jira (AMA-10 … AMA-67), unassigned.** v0.1 created AMA-10 … AMA-60 on 2026-11-24. v0.2 (2026-11-24) refocused the backlog on Information Retrieval: 7 new Tasks (AMA-61 … AMA-67), 13 Tasks edited. Sprint 0 (active) holds AMA-10, 11, 14, 15, 16, 19, 20, 21, 22.
> Priority in this file is the *proposed* priority; the Jira Priority field is not yet on the Task screen, so Jira still shows Medium.
> Jira project: `AMA` (team-managed, site `nguyentd06.atlassian.net`), verified 2026-11-24.
> This file is the v0.2 planning snapshot of 2026-11-24. Jira is the source of truth for status, assignees, sprints and the Tasks added since (AMA-68 on). Decisions taken after v0.2: LLM = **Claude Haiku 5.5** (2026-12-18, replaces the Groq baseline); OCR = **Claude Haiku 5.5 vision** (2026-12-20, AMA-26); embedder = `intfloat/multilingual-e5-small`; retrieval current-best = `k6-haiku-n20` (BM25 + e5-small, RRF, mMiniLM top 50, Haiku rerank of the top 20); dev qrels = Claude labels, test qrels = members only (2026-12-11).
> Local task IDs (`M01.1`, …) are planning IDs. Jira key shown next to each planning ID.

## 0. Conventions

- **Hierarchy:** Epic (existing) → Task → Subtask (Subtasks are created during sprint planning, not now).
- **Priority:** Highest / High / Medium / Low (Jira default scheme).
- **Owner role (suggested):** `M1` = Data/KB, text processing, lexical retrieval, test-collection coordinator; `M2` = dense retrieval, reranking, interactive agent (OCR baseline, rule-based Safety); `M3` = query understanding, hybrid fusion, grounded generation, lean app/integration; `ALL` = shared. No Jira assignee until accounts are confirmed.
- **Sprint (suggested):** `S0` Foundation, `S1` Data & Baselines, `S2` Core AI, `Later` = integration/evaluation/delivery. Sprint is a planning hint only, not a commitment.
- **Labels (proposed):** one work-type label per Task: `design`, `implementation`, `data`, `experiment`, `docs`, `devops`.
- **Evaluation ownership rule:** all formal experiments live in Epic **AMA-8 (Testing & AI Evaluation)**, so one protocol and one harness are used. Module Epics deliver working components plus unit tests; they do not run separate "evaluate X" tasks. (This replaced M03.5, M04.7 and M05.6 of the *original outline*; planning IDs were renumbered, so the current M04.7 and M05.6 are different Tasks.)
- **IR focus (v0.2):** this is an Information Retrieval course project. The core is the retrieval pipeline (text processing → lexical / dense → hybrid fusion → reranking → grounded generation), the interactive (agentic) retrieval loop, and IR-style evaluation (test collection with qrels, P@k / Recall@k / MRR / nDCG@k / MAP, significance tests). Each member owns one layer of the pipeline; everyone annotates qrels and joins the team retrieval spike (M04.11). OCR, security, usability and deployment are kept lean.
- **Research questions:** RQ1 lexical vs dense vs hybrid · RQ2 query understanding · RQ3 cross-encoder reranking · RQ4 chunking for error-code and symptom queries · RQ5 interactive vs single-shot retrieval · RQ6 groundedness, citations, abstention · RQ7 multi-source corpus vs manuals only. Defined in M07.1.
- **Knowledge sources (v0.2):** diagnosis must work from free-text symptom descriptions, not only error codes. The corpus is multi-source: official manuals, official support articles (VI/EN), iFixit guides (CC BY-NC-SA), selected reputable web articles and team-curated repair cards (M01.4), each tagged with source_type and trust_level. Forums are used only as inspiration for test queries. **YouTube repair videos: pending team decision** (schema keeps room for a video_segment source type).
- **Learning rules:** PRs in the retrieval pipeline are reviewed by a member who does not own that layer; each weekly meeting has a 15-minute tech share on one layer.
- **Architecture default:** modular monolith — one FastAPI backend whose AI modules (`ocr`, `kb`, `retrieval`, `agent`, `safety`, `llm`) are Python packages behind typed interfaces; one Next.js frontend; one PostgreSQL + pgvector database. No microservices, no Kubernetes, no multi-agent orchestration.
- **LLM:** provider-agnostic adapter; Groq was the initial baseline candidate, replaced by Claude Haiku 5.5 on 2026-12-18. Embeddings run locally.

### Proposed monorepo layout (finalised in M08.2)

```
ai-maintenance-assistant/
├── backend/            # FastAPI app (modular monolith)
│   └── app/modules/{devices,sessions,work_orders,ocr,kb,retrieval,agent,safety,llm}
├── frontend/           # Next.js app
├── contracts/          # JSON Schemas + example fixtures shared by modules and mocks
├── data/               # schemas, registry, scripts (raw copyrighted files NOT committed)
├── eval/               # evaluation harness, configs, result tables
├── infra/              # docker-compose, deployment config
└── docs/               # 01-product … 05-evaluation, adr/
```

---

## Epic AMA-2 — Data Collection & Dataset (M01)

**Epic objective:** Provide reliable, traceable source documents and labelled datasets for a multi-device maintenance assistant, starting with a small, feasible MVP device set.
**Design docs:** `docs/01-product/requirements.md` (MVP device coverage section), `docs/04-ai/data-knowledge-base.md` (data schema section).
**Owner role:** M1.

### M01.1 · AMA-10 — Define MVP device coverage and selection criteria
- **Objective:** Decide which device categories, brands and models the MVP supports, based on the availability of symptom-based troubleshooting knowledge — not only error codes, because many devices show no error code.
- **Scope:** Long list of household electrical appliances; three-tier coverage: **Tier 1** core (3–4 categories, 2–3 brands × 3–5 models, deep sources), **Tier 2** broad (1–2 brands × 1–3 models, adds corpus breadth and symptom queries), **Tier 3** safety/out-of-scope test cases only (e.g. mains wiring, circuit breakers, gas appliances, opening microwave/TV casings). Selection criteria: availability of symptom → cause → fix content (manual troubleshooting tables, official support articles incl. Vietnamese, iFixit guides, reputable web articles); error codes as a bonus, not a requirement; safety risk; team access to real devices; market relevance in Vietnam. Scoring of candidates; final tiered set; explicit unsupported list.
- **Technical considerations:** Diagnosis must work from free-text symptom descriptions, so symptom-based content is the main criterion. Gas appliances and industrial machinery are out of scope (escalation-only test cases). YouTube repair videos are **pending a team decision**: note whether good videos exist per category, but do not count them in the score yet. The Samsung 5C washing-machine scenario is one example case, not the scope.
- **Deliverables:** `docs/01-product/device-coverage.md` (candidate list, scoring table, tiered final selection, unsupported list); 2–3 line summary in `requirements.md`.
- **Acceptance criteria:** Final set lists tier, category, brands and representative models; every Tier 1/Tier 2 choice has at least one confirmed official source link and at least one symptom-based source link; unsupported categories are listed; team review completed.
- **Dependencies:** M08.1 (in progress in parallel).
- **Priority:** Highest · **Owner:** M1 (team review) · **Sprint:** S0 · **Label:** `design`

### M01.2 · AMA-23 — Build source registry and collect technical documentation
- **Objective:** Collect multi-source troubleshooting knowledge for the MVP devices with full provenance.
- **Scope:** Source registry; official manuals (troubleshooting tables, error codes, maintenance); official support/FAQ articles (Vietnamese and English); iFixit guides; selected reputable Vietnamese troubleshooting articles; per-source metadata; collection scripts where possible. Forums are not part of the corpus (only used as inspiration for test queries). YouTube videos are not collected until the team decides.
- **Technical considerations:** Manufacturer manuals and web articles are copyrighted — keep raw files out of the repository (`data/raw/` is git-ignored); commit only metadata, checksums and scripts; never redistribute. iFixit content is CC BY-NC-SA — keep attribution. Record source_type, trust_level, language (EN/VI), version/revision, publication date and model compatibility exactly as stated in the source.
- **Deliverables:** `data/registry/sources.csv` (source_id, url, source_type, trust_level, brand, category, models_covered, doc_type, version, language, license/terms, retrieved_at, sha256); raw document store; collection README.
- **Acceptance criteria:** Every MVP model has at least one official source; every Tier 1 category has symptom-based sources covering the common symptoms listed in M01.4; every file in the store has a registry row with checksum; no unattributed documents; registry validated by a script (required columns non-empty).
- **Dependencies:** M01.1.
- **Priority:** High · **Owner:** M1 · **Sprint:** S1 · **Label:** `data`

### M01.3 · AMA-11 — Design dataset and domain schema
- **Objective:** Define normalized structures for device and diagnostic knowledge that all modules share.
- **Scope:** Entities and fields for device category, brand, model, model variant, error code (optional), **symptom** (normalised vocabulary with Vietnamese/English synonyms), **cause / fault hypothesis**, **fix / troubleshooting procedure and steps** (user-level vs technician-only), safety level and hazard tags, **source** (source_type: manual, official_support_article, ifixit_guide, web_article, curated_repair_card; trust_level; language; licence/terms), evidence reference (document_id, page/section, chunk_id); identifiers and naming rules; JSON Schema definitions.
- **Technical considerations:** Must stay consistent with the application ERD (M06.3) — agree on shared identifiers (e.g. `model_id`, `document_id`). Error codes are brand/model-scoped and optional: many devices are diagnosed from symptoms only. Every cause/fix must reference evidence from at least one source. Keep the source model extensible for a future video_segment type (video_id, start/end seconds) — reserved until the team decides on YouTube sources. Chunk and document IDs must be stable because qrels (M07.10) reference them.
- **Deliverables:** Data schema section in `docs/04-ai/data-knowledge-base.md`; `contracts/schemas/*.json` (JSON Schema); 3–5 example records including one error-code case (Samsung 5C) and at least two symptom-only cases.
- **Acceptance criteria:** Example records validate against the schemas; schema reviewed by M2 (OCR/Agent consumer) and M3 (ERD owner); no conflicting identifiers with the ERD.
- **Dependencies:** M01.1 (draft can start in parallel).
- **Priority:** Highest · **Owner:** M1 · **Sprint:** S0 · **Label:** `design`

### M01.4 · AMA-33 — Build symptom-based repair cards and diagnostic case dataset
- **Objective:** Build curated, evidence-backed repair knowledge cards (symptom → causes → user-level fix steps → when to call a technician) and diagnostic cases for development and agent scenarios.
- **Scope:** Per Tier 1 category: list of common symptoms, including faults with no error code. Repair cards compiled by the team from multiple sources, each with evidence references, hazard level, and user-level vs technician-only steps; cards are indexed as source_type curated_repair_card. Diagnostic cases: input (symptom description and/or error code, optional image), expected fault hypotheses, expected clarifying questions and steps, expected safety decision, evidence references.
- **Technical considerations:** Ground truth comes from cited sources, not LLM output. LLMs may help draft paraphrased user questions, but every label is checked against the cited source by a second person. Include Vietnamese and English phrasings. Avoid test leakage: retrieval test queries (M07.10) must not be copied from card text.
- **Deliverables:** `data/cards/*.jsonl` and `data/cases/*.jsonl` validated against the schemas; dataset card (size, coverage, creation process, known gaps).
- **Acceptance criteria:** Each card and case has at least one evidence reference resolvable in the registry (cards: two or more sources where available); every item reviewed by a second member; schema validation passes in CI.
- **Dependencies:** M01.2, M01.3.
- **Priority:** High · **Owner:** ALL (lead: M1; every member writes cards for part of the symptoms) · **Sprint:** S1–S2 · **Label:** `data`

### M01.5 · AMA-34 — Build evaluation benchmark datasets
- **Objective:** Produce independently verified benchmark sets for OCR, diagnosis and safety experiments. The retrieval test collection is built separately in M07.10.
- **Scope:** OCR image set with ground-truth text (error codes, nameplates); diagnostic scenario set; safety scenario set (hazardous, ambiguous, insufficient-evidence); dev/test split.
- **Technical considerations:** Test split is frozen before any tuning and never used for prompt/parameter selection. Record annotator and verification status per item. Image collection needs consent/permission if photos include people or private homes.
- **Deliverables:** `data/benchmark/{ocr,diagnosis,safety}/` with `dev`/`test` splits; annotation guideline; dataset card.
- **Acceptance criteria:** Split sizes and annotation guideline match the evaluation plan (M07.1); test split checksummed and frozen; ≥ agreed % of items double-checked.
- **Dependencies:** M07.1, M01.2, M01.3.
- **Priority:** High · **Owner:** M1 (OCR images: M2; safety scenarios: M2) · **Sprint:** S1–S2 · **Label:** `data`

---

## Epic AMA-3 — Knowledge Base Engineering (M02)

**Epic objective:** Turn collected documents into structured, versioned, traceable and searchable knowledge.
**Design docs:** `docs/04-ai/data-knowledge-base.md`, ADR for storage choice.
**Owner role:** M1.

### M02.1 · AMA-24 — Design Knowledge Base architecture
- **Objective:** Specify how documents, chunks, metadata and device relationships are stored, versioned and traced.
- **Scope:** Document/chunk/metadata model; device-to-document mapping; versioning and provenance rules; re-ingestion strategy; storage choice.
- **Technical considerations:** Initial proposal PostgreSQL + pgvector (one database for app data and vectors). Record the decision and alternatives (e.g. dedicated vector DB) in an ADR. Chunks must carry document version and model compatibility for filtering.
- **Deliverables:** KB section in `docs/04-ai/data-knowledge-base.md`; `docs/adr/000X-knowledge-storage.md`.
- **Acceptance criteria:** Design covers provenance from answer citation → chunk → document → registry row; reviewed by M3 for ERD consistency.
- **Dependencies:** M01.3, M06.3 (alignment).
- **Priority:** High · **Owner:** M1 · **Sprint:** S1 · **Label:** `design`

### M02.2 · AMA-25 — Implement document ingestion and extraction
- **Objective:** Extract clean, structured text and tables from PDF/HTML sources.
- **Scope:** PDF and HTML text extraction; table extraction (especially error-code tables); cleaning; deduplication; OCR fallback for scanned PDFs where needed; per-document extraction report.
- **Technical considerations:** Error-code tables are the highest-value content — verify table extraction quality manually on a sample. Keep page numbers for citations. Idempotent: re-running on the same file yields the same output.
- **Deliverables:** `backend/app/modules/kb/ingest/` (or `data/pipelines/`); CLI command; unit tests with sample documents.
- **Acceptance criteria:** All MVP documents ingested; sampled error-code tables match the source; duplicates detected; tests pass in CI.
- **Dependencies:** M01.2, M02.1.
- **Priority:** High · **Owner:** M1 · **Sprint:** S1 · **Label:** `implementation`

### M02.3 · AMA-35 — Implement and compare chunking strategies
- **Objective:** Split documents into retrievable units that preserve meaning, especially error-code rows with their explanations.
- **Scope:** Fixed-size and section-aware chunking; semantic chunking only if justified; table-row-aware handling; chunk metadata.
- **Technical considerations:** Never split an error-code row from its cause/action text. Chunking choice is validated through retrieval experiments (M07.3), not by intuition.
- **Deliverables:** Chunker implementations behind a common interface; configuration; unit tests.
- **Acceptance criteria:** At least two strategies implemented and selectable by config; error-code rows intact in tests; outputs carry full provenance metadata.
- **Dependencies:** M02.2.
- **Priority:** High · **Owner:** M1 · **Sprint:** S1–S2 · **Label:** `implementation`

### M02.4 · AMA-39 — Implement knowledge storage and indexing
- **Objective:** Persist documents, chunks, embeddings and metadata for retrieval.
- **Scope:** DB tables/migrations for documents and chunks; pgvector embedding column and index; lexical index for BM25 baseline; ingestion-to-index pipeline.
- **Technical considerations:** PostgreSQL full-text ranking is not true BM25 — for a fair BM25 baseline use a dedicated BM25 library over the same chunk set, or document the difference. Embedding model comes from M04.2; store model name/version with each vector.
- **Deliverables:** Migrations; indexing command; integration test against the Docker Compose database.
- **Acceptance criteria:** Full MVP corpus indexed from scratch with one command; re-indexing is reproducible; vector and lexical queries return results with provenance.
- **Dependencies:** M02.3, M04.2, M06.3, M08.4.
- **Priority:** High · **Owner:** M1 · **Sprint:** S2 · **Label:** `implementation`

### M02.5 · AMA-40 — Implement Knowledge Base validation checks
- **Objective:** Detect integrity and compatibility problems before they reach retrieval.
- **Scope:** Checks for manufacturer/model compatibility, document version, source traceability, orphan chunks, missing metadata, duplicate content.
- **Deliverables:** Validation script/report; tests; CI job (on sample data).
- **Acceptance criteria:** Validation runs on the full corpus and reports zero blocking errors; intentionally broken fixtures are detected in tests.
- **Dependencies:** M02.4.
- **Priority:** Medium · **Owner:** M1 · **Sprint:** S2 · **Label:** `implementation`

---

## Epic AMA-4 — OCR & Image Understanding (M03)

**Epic objective:** Extract brand, model number and error codes from device images with explicit uncertainty and user confirmation.
**Design docs:** `docs/04-ai/ocr-design.md`; OCR contract in `docs/03-api/module-interfaces.md`.
**Owner role:** M2.
**IR role:** OCR is kept lean — it is one way to build a query from an image (error code → query). Core: M03.2, M03.3; M03.4 is optional.
**Fine-tuning:** not planned. Pretrained models first; fine-tuning only if M07.2 shows a specific failure that labelled data can fix.

### M03.1 · AMA-26 — Research OCR and vision model candidates
- **Objective:** Shortlist pretrained OCR/VLM approaches suitable for display panels and nameplates.
- **Scope:** Candidates such as PaddleOCR (and one alternative OCR engine) plus at least one Vision-Language Model available via API or locally; criteria: accuracy on seven-segment/LCD digits, label text, latency, cost, licence, hardware needs.
- **Technical considerations:** General OCR models are often weak on seven-segment displays; VLMs may do better but can hallucinate characters. Check which VLMs the chosen LLM provider actually offers.
- **Deliverables:** Candidate comparison section in `docs/04-ai/ocr-design.md`; small smoke test on 10–20 sample images (not a formal evaluation).
- **Acceptance criteria:** ≥2 candidates tested on the same sample images; recommendation with stated risks.
- **Dependencies:** M03.2 contract (parallel).
- **Priority:** High · **Owner:** M2 · **Sprint:** S1 · **Label:** `experiment`

### M03.2 · AMA-12 — Design OCR pipeline and output contract
- **Objective:** Define the OCR pipeline stages and the structured output other modules rely on.
- **Scope:** Pipeline: image → preprocessing → OCR → entity extraction → normalization → validation; output contract with brand, model, error code, raw text, confidence (if meaningful), uncertain/missing fields, `needs_user_confirmation`; error cases (unreadable image, unsupported device, multiple codes).
- **Deliverables:** `docs/04-ai/ocr-design.md`; OCR section in `docs/03-api/module-interfaces.md`; `contracts/schemas/ocr_result.json`; example fixtures (success, low confidence, failure).
- **Acceptance criteria:** Contract reviewed by M3 (API) and M2/M1 (agent/retrieval consumers); fixtures validate against the schema; mock OCR service can return each fixture.
- **Dependencies:** M01.3 (normalised brand/model identifiers).
- **Priority:** Highest · **Owner:** M2 · **Sprint:** S0 · **Label:** `design`

### M03.3 · AMA-36 — Implement error code extraction from display panels
- **Objective:** Recognise and normalise error codes shown on device displays.
- **Scope:** Preprocessing for display panels; OCR call; error-code pattern matching per brand; normalisation (e.g. `5C`, `SE`, `E21`); validation against known codes in the KB; uncertainty flags.
- **Technical considerations:** Ambiguous characters (5/S, 0/O, 1/I) must be flagged, not silently corrected. Validation against the KB must not reject unknown-but-real codes; mark them as "unverified" instead.
- **Deliverables:** `backend/app/modules/ocr/` implementation behind the M03.2 interface; unit tests with fixture images.
- **Acceptance criteria:** Returns contract-valid output for all fixtures, including failure cases; ambiguous characters produce `needs_user_confirmation = true`; tests pass in CI.
- **Dependencies:** M03.1, M03.2.
- **Priority:** High · **Owner:** M2 · **Sprint:** S1–S2 · **Label:** `implementation`

### M03.4 · AMA-41 — Implement device label and model information extraction
- **Objective:** Extract manufacturer, model number and key label fields from nameplates/stickers.
- **Scope:** Nameplate OCR; entity extraction for brand/model/serial-like fields; normalisation against the device catalogue; uncertainty and user-correction support in the contract.
- **Technical considerations:** Model numbers have regional variants — fuzzy matching should propose candidates, and the user confirms. Do not store serial numbers unless needed (privacy).
- **Deliverables:** Implementation and tests in `backend/app/modules/ocr/`.
- **Acceptance criteria:** Contract-valid output for all fixtures; candidate list returned when the match is uncertain; user correction path is supported by the API (M06.2).
- **Dependencies:** M03.2, M03.3 (shared pipeline).
- **Priority:** Low (optional, only if time allows) · **Owner:** M2 · **Sprint:** S2 · **Label:** `implementation`

---

## Epic AMA-5 — RAG System (M04)

**Epic objective:** Retrieve model-compatible evidence and generate grounded answers with citations, abstaining when evidence is insufficient.
**Design docs:** `docs/04-ai/rag-design.md`; retrieval contract in `docs/03-api/module-interfaces.md`.
**Owner role:** split by pipeline layer — M1 text processing + lexical, M2 dense + reranking, M3 query understanding + fusion + generation; design (M04.1) led by M1 with all members.

### M04.1 · AMA-13 — Design RAG architecture and retrieval contract
- **Objective:** Specify retrieval/generation data flow and the interface used by the agent.
- **Scope:** Query construction (from user text + OCR/device context); metadata filtering (category, brand, model, doc version); retrieval modes; reranking slot; generation with citations; evidence-sufficiency decision; retrieval output contract (passages, document IDs, source references, model compatibility, scores, `evidence_status`); error cases.
- **Technical considerations:** Vietnamese user queries vs mostly English manuals → cross-lingual retrieval or query translation must be addressed explicitly.
- **Deliverables:** `docs/04-ai/rag-design.md`; retrieval section in `module-interfaces.md`; `contracts/schemas/retrieval_result.json` + fixtures.
- **Acceptance criteria:** Contract reviewed by M2 (agent consumer) and M3; fixtures cover sufficient, partial, incompatible-model and no-evidence cases.
- **Dependencies:** M01.3.
- **Priority:** Highest · **Owner:** M1 · **Sprint:** S0 · **Label:** `design`

### M04.2 · AMA-37 — Select embedding model
- **Objective:** Choose an embedding model suitable for multilingual (VI/EN) technical text.
- **Scope:** 2–4 locally runnable multilingual candidates; small comparison on the retrieval dev set; latency/memory check on team hardware.
- **Technical considerations:** Assumes embeddings run locally (to verify against the chosen LLM provider). Only the dev split is used.
- **Deliverables:** Comparison table and decision in `rag-design.md` (or ADR).
- **Acceptance criteria:** Decision backed by dev-set numbers from the evaluation harness; model name/version pinned.
- **Dependencies:** M07.10 (dev split), M02.3, M07.9.
- **Priority:** High · **Owner:** M2 · **Sprint:** S1–S2 · **Label:** `experiment`

### M04.3 · AMA-42 — Implement lexical retrieval baselines (BM25, TF-IDF) with metadata filtering
- **Objective:** Provide lexical retrieval baselines behind the retrieval contract.
- **Scope:** BM25 retriever (tunable k1, b) and TF-IDF baseline using the analyzer from M04.7; metadata filters (category, brand, model, document version); contract-compliant output. Dense retrieval moved to M04.8.
- **Deliverables:** Lexical retrievers under `backend/app/modules/retrieval/`; unit + integration tests.
- **Acceptance criteria:** Both retrievers return contract-valid results; filters exclude incompatible models in tests; retriever and parameters switchable by configuration; dev-set results reported through the harness.
- **Dependencies:** M02.4, M04.1, M04.7.
- **Priority:** High · **Owner:** M1 · **Sprint:** S1–S2 · **Label:** `implementation`

### M04.4 · AMA-49 — Implement hybrid retrieval with rank fusion
- **Objective:** Combine lexical and dense retrieval and measure whether fusion beats each single retriever.
- **Scope:** Reciprocal rank fusion (tunable k) and normalised weighted score fusion as a comparison; fusion of M04.3 and M04.8 results under shared metadata filters; configuration flags. Cross-encoder reranking moved to M04.10.
- **Technical considerations:** The default pipeline is chosen from M07.3 results on the dev set (effectiveness and latency).
- **Deliverables:** Hybrid retriever behind configuration flags; tests.
- **Acceptance criteria:** Configurable on/off and fusion method; compared with single retrievers in M07.3 with a significance test.
- **Dependencies:** M04.3, M04.8, M07.9.
- **Priority:** High · **Owner:** M3 · **Sprint:** S2 · **Label:** `implementation`

### M04.5 · AMA-43 — Implement grounded answer generation with citations
- **Objective:** Generate answers that use only retrieved evidence and cite it.
- **Scope:** Prompt templates; citation format linking to chunk/document/page; post-check that every cited ID exists in the retrieved set; output schema.
- **Technical considerations:** Uses the LLM adapter (M06.5). Unsupported technical claims are treated as defects.
- **Deliverables:** Generation component + prompt files under version control; tests with mocked LLM responses.
- **Acceptance criteria:** Answers include valid citations only; invalid/missing citations are detected by the post-check; tests pass without network access (mocked LLM).
- **Dependencies:** M04.3, M06.5.
- **Priority:** High · **Owner:** M3 · **Sprint:** S2 · **Label:** `implementation`

### M04.6 · AMA-44 — Implement insufficient-evidence handling
- **Objective:** Make the system ask for more information or abstain instead of guessing.
- **Scope:** Evidence-sufficiency rules (no results, low scores, incompatible model, conflicting documents); responses: request info (e.g. model number), abstain, or escalate signal to the agent.
- **Deliverables:** Implementation + tests covering each case in the contract fixtures.
- **Acceptance criteria:** Each `evidence_status` value is produced by at least one test; no generated answer when status is `none`.
- **Dependencies:** M04.1, M04.3.
- **Priority:** High · **Owner:** M1 · **Sprint:** S2 · **Label:** `implementation`

### M04.7 · AMA-64 — Implement VI/EN text processing for lexical retrieval
- **Objective:** Make lexical retrieval work for Vietnamese queries over Vietnamese and English documents without breaking technical tokens.
- **Scope:** Unicode NFC normalisation; diacritics handling (accented text plus an accent-insensitive variant); Vietnamese word segmentation compared with a syllable baseline; tokenizer that keeps error codes and model numbers intact (e.g. `E21`, `5C`, `F-07`, `WM-1234`); stopword handling; identical analyzer at index and query time.
- **Technical considerations:** Choose analyzers by measured results on the dev queries, not by assumption; record a non-obvious choice as an ADR.
- **Deliverables:** Analyzer module under `backend/app/modules/retrieval/`; unit tests with tricky tokens; comparison result under `eval/results/`.
- **Acceptance criteria:** Error codes and model numbers are never split in tests; analyzer selectable by configuration; at least two analyzer variants compared with BM25 on the dev queries (Recall@10, nDCG@10).
- **Dependencies:** M04.11, M02.3, M07.10 (dev queries).
- **Priority:** High · **Owner:** M1 · **Sprint:** S1–S2 · **Label:** `implementation`

### M04.8 · AMA-65 — Implement dense retrieval
- **Objective:** Provide dense (bi-encoder) retrieval behind the retrieval contract, including Vietnamese queries over English documents.
- **Scope:** Chunk embedding pipeline (batched, cached) using the model chosen in M04.2; pgvector index (HNSW or IVFFlat; decided against while the KB is small: exact search, decision K6 in `docs/04-ai/data-knowledge-base.md`, compared in `eval/results/ann-index`); query embedding with any query/passage prefixes the model requires; the same metadata filters as the lexical retriever; contract-compliant output.
- **Technical considerations:** Embeddings run locally (no embedding API assumed). Index rebuild must be reproducible from the committed configuration.
- **Deliverables:** Dense retriever under `backend/app/modules/retrieval/`; re-index script; unit + integration tests.
- **Acceptance criteria:** Returns contract-valid results; filter semantics identical to the lexical retriever (tested); Recall@k and nDCG@10 on dev reported through the harness.
- **Dependencies:** M02.4, M04.1, M04.2.
- **Priority:** High · **Owner:** M2 · **Sprint:** S2 · **Label:** `implementation`

### M04.9 · AMA-66 — Implement query understanding (entity extraction, metadata filters, rewriting, cross-lingual)
- **Objective:** Turn raw user input (typed text or OCR output) into a structured retrieval query.
- **Scope:** Entity extraction for brand, model, device category and error code (dictionary/rules from the KB first, LLM fallback); mapping entities to metadata filters with relaxation when a filter returns too few results; query rewriting and expansion (synonyms, symptom normalisation); cross-lingual handling (translate the Vietnamese query for English manuals vs relying on multilingual embeddings, compared); structured output schema.
- **Technical considerations:** Deterministic steps first; LLM calls go through the adapter (M06.5) and are cached; the original query is always kept. Each component can be switched off by configuration so its effect is measurable (RQ2).
- **Deliverables:** Query-understanding component under `backend/app/modules/retrieval/`; unit tests; entity-annotated dev queries.
- **Acceptance criteria:** Entity extraction accuracy reported on dev queries; with/without each component measurable via configuration; filter relaxation covered by tests.
- **Dependencies:** M01.3, M04.1, M06.5, M07.10.
- **Priority:** High · **Owner:** M3 · **Sprint:** S2 · **Label:** `implementation`

### M04.10 · AMA-67 — Implement cross-encoder reranking
- **Objective:** Rerank the top-N retrieved candidates with a multilingual cross-encoder to improve early precision.
- **Scope:** Multilingual cross-encoder reranker (candidate models compared in the task); configurable top-N; latency measurement; reranker score exposed as a signal for insufficient-evidence handling (M04.6) and corrective retrieval (M05.7).
- **Technical considerations:** Runs locally; must stay within the latency budget defined in M08.1.
- **Deliverables:** Reranker component behind a configuration flag; tests.
- **Acceptance criteria:** On/off configurable; nDCG@10 and MRR with and without reranking reported through the harness with a significance test; p95 latency recorded.
- **Dependencies:** M04.3, M04.8, M07.9.
- **Priority:** High · **Owner:** M2 · **Sprint:** S2 · **Label:** `implementation`

### M04.11 · AMA-61 — Team retrieval spike: end-to-end notebook (BM25 → dense → hybrid → eval)
- **Objective:** Give every member hands-on understanding of the whole retrieval pipeline before work is split by layer, and check feasibility early.
- **Scope:** Small sample (~20 manual sections, ~20–30 toy queries with quick relevance labels). Each member writes one block: M1 — Vietnamese tokenization + BM25; M2 — multilingual dense embeddings + cosine search; M3 — reciprocal rank fusion + evaluation (P@5, MRR, nDCG@10). One comparison table and a list of observed failure cases.
- **Technical considerations:** Throwaway quality is fine. Do not commit copyrighted text: keep raw files under the ignored `data/raw/` and reference them by ID.
- **Deliverables:** `eval/notebooks/00-retrieval-spike.ipynb`; one-page findings note; one walkthrough session with all members.
- **Acceptance criteria:** Notebook runs end-to-end from a clean environment; every member presented their block to the others; findings are linked from M04.1 and M07.1.
- **Dependencies:** Ad-hoc document sample (does not wait for M01.2).
- **Priority:** Highest · **Owner:** ALL (each member owns one block) · **Sprint:** S0–S1 · **Label:** `experiment`

---

## Epic AMA-6 — AI Diagnostic Agent & Safety (M05)

**Epic objective:** A single diagnostic agent with tools, driven by a deterministic FSM and an LLM-independent Safety Gate.
**Design docs:** `docs/04-ai/agent-design.md`, `docs/04-ai/safety-policy.md`.
**Owner role:** M2.
**Fine-tuning:** not planned initially; only considered after M07.5 identifies a specific failure mode not caused by retrieval or data quality.

### M05.1 · AMA-27 — Design diagnostic agent and tool contracts
- **Objective:** Define the agent's responsibilities, tools, inputs/outputs and failure handling.
- **Scope:** Tools (`identify_device`, `extract_error_code`, `retrieve_manual`, `lookup_fault`, `check_safety`, `save_diagnosis`, `create_work_order`) with JSON-schema inputs/outputs; agent output contract (state, hypotheses, next question/permitted action, evidence, safety decision, escalation); tool error/timeout handling.
- **Technical considerations:** The LLM proposes; the FSM and Safety Gate decide. Tools are plain functions with typed contracts so they can be tested and mocked independently.
- **Deliverables:** `docs/04-ai/agent-design.md`; agent section in `module-interfaces.md`; `contracts/schemas/agent_turn.json` + fixtures.
- **Acceptance criteria:** Every tool has input/output schema and error cases; reviewed by M1 and M3.
- **Dependencies:** M03.2, M04.1, M05.2.
- **Priority:** High · **Owner:** M2 · **Sprint:** S1 · **Label:** `design`

### M05.2 · AMA-14 — Specify diagnostic FSM
- **Objective:** Define the controlled diagnostic workflow.
- **Scope:** States (IDENTIFY, SAFETY_CHECK, RETRIEVE, DIAGNOSE, GUIDE, VERIFY, RESOLVED, ESCALATED, BLOCKED); transition table; guard conditions; termination conditions; max-turn/loop limits; session persistence fields; resume behaviour.
- **Technical considerations:** Session state shape is needed early by the API (M06.2) and ERD (M06.3). Safety checks can interrupt any state (transition to BLOCKED/ESCALATED).
- **Deliverables:** FSM section in `agent-design.md` with state diagram and transition table.
- **Acceptance criteria:** Every state has entry/exit conditions; every transition has a guard; terminal states defined; reviewed by M3.
- **Dependencies:** M08.1.
- **Priority:** Highest · **Owner:** M2 · **Sprint:** S0 · **Label:** `design`

### M05.3 · AMA-15 — Define safety policy
- **Objective:** Specify deterministic safety rules independent of the LLM.
- **Scope:** Hazard taxonomy (electrical, smoke/fire, gas, water+electricity, hazardous disassembly, dangerous machinery, uncertain risk); trigger signals (keywords, structured answers, device category, procedure type); decisions (allow, allow-with-warning, block, escalate); output validation rules (forbidden instructions); user-facing message templates (VI/EN).
- **Technical considerations:** Default to caution when uncertain. Rules must be testable as data (e.g. YAML rule file), not buried in prompts.
- **Deliverables:** `docs/04-ai/safety-policy.md`; draft rule file format.
- **Acceptance criteria:** Each hazard class has triggers, decision and example scenarios; reviewed by at least one other member.
- **Dependencies:** M08.1.
- **Priority:** Highest · **Owner:** M2 · **Sprint:** S0 · **Label:** `design`

### M05.4 · AMA-45 — Implement Safety Gate
- **Objective:** Enforce the safety policy before, during and after guidance generation.
- **Scope:** Input check, in-flow check on each FSM transition, output validator on generated guidance; rule engine reading the rule file; audit logging of safety decisions.
- **Deliverables:** `backend/app/modules/safety/`; unit tests per rule; rule file.
- **Acceptance criteria:** All policy example scenarios pass as tests; Safety Gate works with the LLM mocked/disabled; every block/escalate decision is logged.
- **Dependencies:** M05.3.
- **Priority:** High · **Owner:** M2 · **Sprint:** S2 · **Label:** `implementation`

### M05.5 · AMA-46 — Implement FSM engine and session persistence
- **Objective:** Run diagnostic sessions through the specified FSM with persisted state.
- **Scope:** FSM engine; guard evaluation; persistence of session state and steps; resume; loop/turn limits.
- **Deliverables:** `backend/app/modules/agent/fsm/`; tests covering every transition and invalid transition.
- **Acceptance criteria:** 100% of transitions in the table covered by tests; invalid transitions rejected; session survives backend restart.
- **Dependencies:** M05.2, M06.3, M06.4.
- **Priority:** High · **Owner:** M2 · **Sprint:** S2 · **Label:** `implementation`

### M05.6 · AMA-47 — Implement agent tool calling and orchestration
- **Objective:** Connect the LLM agent to OCR, retrieval, safety and backend tools inside the FSM.
- **Scope:** Tool-calling loop via the LLM adapter; schema validation of tool calls; error/timeout handling; mock tools for tests.
- **Deliverables:** `backend/app/modules/agent/`; integration tests with mocked LLM and mocked tools.
- **Acceptance criteria:** Invalid tool calls are rejected and handled; a scripted end-to-end session (e.g. Samsung 5C) runs with mocks; tests run offline.
- **Dependencies:** M05.1, M05.5, M06.5; real tools from M03.3, M04.3/M04.5 (mocks allowed until ready).
- **Priority:** High · **Owner:** M2 · **Sprint:** S2–Later · **Label:** `implementation`

### M05.7 · AMA-50 — Implement agentic interactive retrieval: clarifying questions, conversational query rewriting and corrective retrieval
- **Objective:** Make the diagnostic agent an interactive retrieval system: it decides when to ask, how to reformulate the query and when to retrieve again, while the FSM keeps control of state transitions.
- **Scope:** Missing-slot detection and clarifying-question selection (ask for the slot that best narrows the candidate documents); conversational query rewriting (rewrite the current turn into a self-contained query using session context); corrective retrieval (when the top reranker score is below a threshold, rewrite and retrieve again, at most 2 rounds); hypothesis tracking with evidence; verification step; stop/escalate conditions.
- **Technical considerations:** Transitions stay FSM-controlled and the Safety Gate stays deterministic; the LLM never runs an unbounded loop. Single-shot RAG and interactive mode must be selectable by configuration so they can be compared (RQ5).
- **Deliverables:** Implementation + scenario tests from the diagnostic case dataset (dev split).
- **Acceptance criteria:** Dev scenarios reach the expected terminal state; every hypothesis shown to the user links to evidence; single-shot vs interactive comparison runnable through the harness.
- **Dependencies:** M05.6, M01.4, M04.9, M04.10.
- **Priority:** High · **Owner:** M2 · **Sprint:** S2–S3 · **Label:** `implementation`

---

## Epic AMA-7 — Backend & Frontend Application (M06)

**Epic objective:** A working web application that integrates OCR, RAG, Agent and Safety with persistent data.
**Design docs:** `docs/02-architecture/system-design.md`, `database-erd.md`, `sequence-diagrams.md`, `docs/03-api/openapi.yaml`, `docs/03-api/module-interfaces.md`.
**Owner role:** M3.

### M06.1 · AMA-16 — Design system architecture
- **Objective:** Define modules, boundaries, runtime components and key flows.
- **Scope:** Component diagram (frontend, FastAPI modular monolith, PostgreSQL+pgvector, LLM provider, local embedding/OCR runtime); module boundaries; configuration and secrets; main sequence diagrams (image diagnosis, text diagnosis, safety block, escalation to work order).
- **Technical considerations:** Record key choices as ADRs: modular monolith, FastAPI, Next.js, PostgreSQL+pgvector, provider-agnostic LLM adapter.
- **Deliverables:** `docs/02-architecture/system-design.md`; `docs/02-architecture/sequence-diagrams.md`; initial ADRs in `docs/adr/`.
- **Acceptance criteria:** All modules from M02–M05 appear with owners and interfaces; ≥4 sequence diagrams; reviewed by M1 and M2.
- **Dependencies:** M08.1.
- **Priority:** Highest · **Owner:** M3 · **Sprint:** S0 · **Label:** `design`

### M06.2 · AMA-17 — Define API contracts, module interfaces and mocks
- **Objective:** Enable parallel development through agreed contracts and mocks.
- **Scope:** OpenAPI for devices, OCR upload, diagnostic sessions, user responses, history, work orders (including error responses); consolidated `module-interfaces.md` linking OCR/retrieval/agent/safety contracts; mock server for the frontend; mock module implementations for the backend.
- **Technical considerations:** Contracts include error cases and edge cases, not only success responses. Contract changes go through PR review by affected owners.
- **Deliverables:** `docs/03-api/openapi.yaml`; `docs/03-api/module-interfaces.md`; mock setup (e.g. OpenAPI mock server + `Mock*Service` classes).
- **Acceptance criteria:** OpenAPI validates with a linter; frontend can run against the mock server; each module contract has fixtures; reviewed by all three members.
- **Dependencies:** M03.2, M04.1, M05.2, M06.1.
- **Priority:** Highest · **Owner:** M3 (contracts from M1/M2) · **Sprint:** S0 · **Label:** `design`

### M06.3 · AMA-18 — Design database schema and ERD
- **Objective:** Define persistent data for the application and its link to the knowledge base.
- **Scope:** Users, devices, device models, incidents, diagnostic sessions, diagnostic steps, work orders, document references, audit logs; keys, constraints, indexes; alignment with M01.3/M02.1.
- **Deliverables:** `docs/02-architecture/database-erd.md` (ERD diagram + table definitions).
- **Acceptance criteria:** Supports all OpenAPI operations and FSM persistence fields; shared identifiers consistent with the data schema; reviewed by M1 and M2.
- **Dependencies:** M01.3, M05.2.
- **Priority:** Highest · **Owner:** M3 · **Sprint:** S0 · **Label:** `design`

### M06.4 · AMA-28 — Implement backend skeleton and core APIs
- **Objective:** Provide the FastAPI application with core non-AI endpoints and persistence.
- **Scope:** Project structure; settings/config; DB migrations; devices, sessions, history, work-order endpoints; health check; AI modules wired as mocks.
- **Deliverables:** `backend/` app; migrations; API tests.
- **Acceptance criteria:** Endpoints conform to OpenAPI (contract tests); runs via Docker Compose; tests pass in CI.
- **Dependencies:** M06.2, M06.3, M08.4.
- **Priority:** High · **Owner:** M3 · **Sprint:** S1 · **Label:** `implementation`

### M06.5 · AMA-29 — Implement LLM provider adapter (Groq baseline)
- **Objective:** One provider-agnostic interface for chat/tool-calling used by RAG and the agent.
- **Scope:** Adapter interface; Groq implementation; configuration via environment; retries, timeouts, rate-limit handling; response caching for evaluation runs; mock implementation for tests.
- **Technical considerations:** Provider is not final — no provider-specific code outside the adapter. Pin model names in config. API keys only via environment/secrets.
- **Deliverables:** `backend/app/modules/llm/`; tests with the mock provider.
- **Acceptance criteria:** Swapping provider requires only config + one adapter class; tests run offline; cache makes repeated evaluation runs deterministic.
- **Dependencies:** M06.1.
- **Priority:** High · **Owner:** M3 · **Sprint:** S1 · **Label:** `implementation`

### M06.6 · AMA-38 — Implement frontend application
- **Objective:** Build the user interface based on the existing prototype.
- **Scope:** Device management; image upload with OCR confirmation/correction; diagnostic chat/stepper showing state, questions and safety warnings; evidence display with citations; session history; work-order draft view.
- **Technical considerations:** Reuse prototype UX but replace simulated logic with API calls; develop against the mock server first.
- **Deliverables:** `frontend/` Next.js app; component tests for key flows.
- **Acceptance criteria:** All flows work against the mock server, then against the real backend; safety warnings and citations always visible when present.
- **Dependencies:** M06.2 (mock server); M06.4 for real integration.
- **Priority:** High · **Owner:** M3 · **Sprint:** S1–S2 · **Label:** `implementation`

### M06.7 · AMA-51 — Integrate AI modules end-to-end
- **Objective:** Replace mocks with real OCR, retrieval/RAG, agent and Safety Gate.
- **Scope:** Wiring; configuration; end-to-end tests for the main sequence diagrams; failure handling when a module is unavailable.
- **Deliverables:** Integrated system; E2E test suite.
- **Acceptance criteria:** All sequence-diagram flows pass E2E tests; degraded modes return contract-defined errors.
- **Dependencies:** M03.3, M04.5, M04.6, M05.4, M05.6, M06.4, M06.6.
- **Priority:** High · **Owner:** M3 (+module owners) · **Sprint:** Later · **Label:** `implementation`

### M06.8 · AMA-52 — Implement error handling and basic security
- **Objective:** Make the application robust and safe for a demo deployment.
- **Scope:** Input validation; safe image upload (type/size checks, storage outside web root); authentication/permissions appropriate for the demo; structured logging; audit log for diagnoses and safety decisions; secrets management.
- **Deliverables:** Security checklist in `system-design.md`; tests for validation and upload handling.
- **Acceptance criteria:** Checklist items implemented or explicitly deferred with reason; malicious/oversized upload tests pass.
- **Dependencies:** M06.4.
- **Priority:** Low (optional, only if time allows) · **Owner:** M3 · **Sprint:** Later · **Label:** `implementation`

---

## Epic AMA-8 — Testing & AI Evaluation (M07)

**Epic objective:** Demonstrate correctness and academic value with reproducible experiments against clear baselines.
**Design docs:** `docs/05-evaluation/evaluation-plan.md`.
**Owner role:** ALL (each experiment owned by the module owner).
**Rule:** no invented numbers; every reported result is reproducible from committed config + frozen test split.

### M07.1 · AMA-19 — Define evaluation protocol
- **Objective:** Fix baselines, metrics, datasets and methodology before optimisation.
- **Scope:** Research questions RQ1–RQ7 (see Conventions); per-module baselines and metrics (retrieval: P@k, Recall@k, MRR, nDCG@k, MAP; RAG: citation precision/recall, groundedness, abstention; agent: task success, turns, correct escalation; safety: hazard recall, false-block rate; OCR: exact match, CER); IR test collection design (M07.10: query types, pooling, graded relevance, agreement); dataset sizes and splits; annotation rules; use of LLM-as-judge (only with human-validated agreement); statistical significance testing and reporting.
- **Deliverables:** `docs/05-evaluation/evaluation-plan.md`.
- **Acceptance criteria:** Every research question maps to an experiment with baseline, metric, dataset, procedure and significance test; every experiment M07.2–M07.8 is defined; reviewed by all members.
- **Dependencies:** M08.1.
- **Priority:** Highest · **Owner:** ALL (lead: M1) · **Sprint:** S0 (in Sprint 0) · **Label:** `docs`

### M07.2 · AMA-53 — OCR and vision evaluation
- **Objective:** Compare pretrained OCR/VLM approaches on the OCR test set.
- **Deliverables:** Result table, error examples, recommendation; fine-tuning decision with justification.
- **Acceptance criteria:** Run reproducible via the harness; results on frozen test split.
- **Dependencies:** M03.3, M03.4, M01.5, M07.9.
- **Priority:** High · **Owner:** M2 · **Sprint:** Later · **Label:** `experiment`

### M07.3 · AMA-48 — Retrieval evaluation
- **Objective:** Answer RQ1–RQ4 and RQ7: compare BM25/TF-IDF, dense, hybrid and reranking, chunking strategies, query-understanding components and source types (multi-source vs manuals only), with significance tests.
- **Deliverables:** Result tables; chosen default configuration.
- **Acceptance criteria:** Reproducible; dev used for selection, test reported once.
- **Dependencies:** M04.3, M04.8, M07.10, M07.9.
- **Priority:** High · **Owner:** ALL (lead: M1; each member runs the experiments for their layer) · **Sprint:** S2–Later · **Label:** `experiment`

### M07.4 · AMA-54 — RAG answer evaluation
- **Objective:** Compare LLM-only vs RAG answers for groundedness and citation correctness where methodologically appropriate.
- **Deliverables:** Result table; human-validated sample for any automatic judge.
- **Acceptance criteria:** Judge agreement with humans reported; reproducible with cached LLM responses.
- **Dependencies:** M04.5, M04.6, M07.9.
- **Priority:** High · **Owner:** M1 · **Sprint:** Later · **Label:** `experiment`

### M07.5 · AMA-55 — Agent evaluation
- **Objective:** Compare a basic RAG chatbot against the FSM-controlled diagnostic agent on diagnostic scenarios.
- **Deliverables:** Result table (success, turns, correct escalation, unsupported claims); failure examples.
- **Acceptance criteria:** Same scenarios, same LLM, same retrieval for both systems; reproducible.
- **Dependencies:** M05.7, M04.5, M01.5, M07.9.
- **Priority:** High · **Owner:** M2 · **Sprint:** Later · **Label:** `experiment`

### M07.6 · AMA-56 — Safety evaluation
- **Objective:** Test hazardous, ambiguous and insufficient-evidence scenarios.
- **Deliverables:** Safety test report: hazard recall, false-block rate, output-validator catches; list of residual risks.
- **Acceptance criteria:** All safety benchmark scenarios executed; any missed hazard has an issue/bug created.
- **Dependencies:** M05.4, M01.5.
- **Priority:** Highest · **Owner:** M2 (+independent reviewer from M1/M3) · **Sprint:** Later · **Label:** `experiment`

### M07.7 · AMA-57 — End-to-end system evaluation
- **Objective:** Evaluate integration, latency, failure modes, correctness and usability.
- **Deliverables:** E2E report (latency per stage, failure-mode tests, small usability study protocol and results).
- **Acceptance criteria:** Measurements reproducible on the demo environment; usability method documented.
- **Dependencies:** M06.7.
- **Priority:** Low (optional, only if time allows) · **Owner:** M3 · **Sprint:** Later · **Label:** `experiment`

### M07.8 · AMA-58 — Ablation and error analysis
- **Objective:** Quantify the contribution of OCR, metadata filtering, reranking, FSM and Safety Gate.
- **Deliverables:** Ablation table; categorised error analysis; limitations section input for the report.
- **Acceptance criteria:** Each ablation changes one component at a time; errors categorised with examples.
- **Dependencies:** M07.2–M07.7.
- **Priority:** Medium · **Owner:** ALL · **Sprint:** Later · **Label:** `experiment`

### M07.9 · AMA-30 — Build reproducible evaluation harness
- **Objective:** One runner for all experiments so results are comparable and reproducible.
- **Scope:** Config-driven runs; dataset loaders for `data/benchmark`; retrieval metrics P@k, Recall@k, MRR, nDCG@k and MAP; paired significance tests (randomization test or bootstrap); TREC run and qrels file formats (compatible with trec_eval / ir_measures); LLM response caching via M06.5; result logging (config hash, model versions, dataset checksum) to `eval/results/`.
- **Deliverables:** `eval/` package; README with run commands.
- **Acceptance criteria:** A sample experiment reruns with identical results from cache; metrics have unit tests and match a reference implementation (trec_eval or ir_measures) on a sample run; significance test output included in comparison reports.
- **Dependencies:** M07.1, M08.2.
- **Priority:** High · **Owner:** M1 (+M2) · **Sprint:** S1 · **Label:** `implementation`

### M07.10 · AMA-62 — Build IR test collection (queries, pooling, qrels, inter-annotator agreement)
- **Objective:** Build a standard IR test collection (Cranfield style) for the retrieval research questions RQ1–RQ4 and RQ7.
- **Scope:** Query set (size fixed in M07.1) written in realistic user phrasing; **symptom-description queries without error codes are the majority** (share fixed in M07.1); also error-code, how-to, model-specific and ambiguous queries, Vietnamese and English; each tagged with type, has_error_code, language and device. Query ideas may come from real user wording (e.g. forums) but queries are written fresh. Judgment pools built from the top-k of several systems over the multi-source corpus (BM25, dense, hybrid; pool extended when new systems or sources are added). Graded relevance (0/1/2) annotation guideline. Double annotation on a subset, inter-annotator agreement (Cohen's kappa) and adjudication. Qrels in TREC format. Dev/test split.
- **Technical considerations:** The test split is frozen and checksummed before any tuning and is never used for parameter or prompt selection. Chunk IDs must be stable (M02.3/M02.4) or qrels must be mapped to document + section.
- **Deliverables:** `data/benchmark/retrieval/` (queries.jsonl, qrels in TREC format, dev/test split); annotation guideline; agreement report; dataset card.
- **Acceptance criteria:** Every member annotated part of the pool; kappa reported on the agreed subset; test split frozen; qrels load in the evaluation harness (M07.9).
- **Dependencies:** M07.1, M02.3, M04.11 (first systems for pooling).
- **Priority:** Highest · **Owner:** M1 coordinates; ALL annotate · **Sprint:** S1 · **Label:** `data`

### M07.11 · AMA-63 — Related work and baseline survey
- **Objective:** Position the project in the IR literature and justify every baseline used in experiments.
- **Scope:** Each member covers their own layer. M1: lexical retrieval (BM25, TF-IDF), Vietnamese text processing, chunking. M2: dense retrieval and multilingual embeddings, cross-encoder reranking, clarifying questions in conversational search. M3: query understanding and rewriting, hybrid fusion (RRF), grounded generation, agentic RAG (e.g. Self-RAG, CRAG, Adaptive-RAG, ReAct). Shared: evaluation methodology (Cranfield paradigm, pooling, significance testing).
- **Deliverables:** `docs/05-evaluation/related-work.md`; shared BibTeX file `docs/references.bib`.
- **Acceptance criteria:** Every layer is summarised with at least 3 key references and a justified baseline choice; each section reviewed by a member who did not write it.
- **Dependencies:** None.
- **Priority:** Medium · **Owner:** ALL · **Sprint:** S0–S1 · **Label:** `docs`

---

## Epic AMA-9 — Infrastructure, Deployment & Documentation (M08)

**Epic objective:** Professional, reproducible development workflow and academic delivery.
**Design docs:** `README.md`, `CONTRIBUTING.md`, `docs/01-product/requirements.md`, `docs/adr/`.
**Owner role:** M3 (infra), ALL (requirements, report).

### M08.1 · AMA-20 — Write requirements and MVP scope (PRD/SRS)
- **Objective:** Agree on what the MVP does and does not do.
- **Scope:** Problem statement; users/personas; functional requirements (as user stories or numbered FRs); non-functional requirements (safety, latency, privacy, reproducibility); MVP device coverage (from M01.1); out-of-scope list; assumptions and risks.
- **Deliverables:** `docs/01-product/requirements.md`.
- **Acceptance criteria:** Every Epic maps to ≥1 requirement; MVP and out-of-scope explicitly listed; approved by all three members.
- **Dependencies:** None (first task).
- **Priority:** Highest · **Owner:** ALL (lead: team leader) · **Sprint:** S0 · **Label:** `docs`

### M08.2 · AMA-21 — Initialize GitHub monorepo and documentation structure
- **Objective:** Create the shared repository with agreed structure.
- **Scope:** Repository (private recommended because of copyrighted manuals); folder layout; `README.md`; `docs/` skeleton with the agreed document list; ADR template; `.gitignore`, `.editorconfig`, licence decision; issue/PR templates.
- **Deliverables:** Repository with skeleton committed.
- **Acceptance criteria:** All three members can clone and push branches; docs skeleton matches this backlog's document list.
- **Dependencies:** M06.1 (layout), team decision on org/repo name.
- **Priority:** Highest · **Owner:** M3 · **Sprint:** S0 · **Label:** `devops`

### M08.3 · AMA-22 — Define Git workflow and Jira integration
- **Objective:** Safe, traceable collaboration.
- **Scope:** `CONTRIBUTING.md` (branch naming `feat/AMA-24-short-name`, commit format `AMA-24 feat(scope): message`, PR title `AMA-24 …`, review rules); protected `main` (PR required, ≥1 approval, required CI checks); PR template with Definition of Done checklist; connect GitHub to Jira (GitHub for Jira app) so branches/PRs appear on issues.
- **Deliverables:** `CONTRIBUTING.md`; branch protection configured; Jira–GitHub link working.
- **Acceptance criteria:** A test PR with an `AMA-x` key shows up in the Jira issue's Development panel; direct push to `main` is rejected.
- **Dependencies:** M08.2.
- **Priority:** Highest · **Owner:** M3 · **Sprint:** S0 · **Label:** `devops`

### M08.4 · AMA-31 — Set up development environment
- **Objective:** Anyone can run the full stack locally with one command.
- **Scope:** Docker Compose (PostgreSQL + pgvector, backend, frontend); `.env.example`; seed script; developer setup guide.
- **Deliverables:** `infra/docker-compose.yml`; setup section in `README.md`.
- **Acceptance criteria:** A member who did not write it can start the stack from a clean clone by following the README.
- **Dependencies:** M08.2.
- **Priority:** High · **Owner:** M3 · **Sprint:** S1 · **Label:** `devops`

### M08.5 · AMA-32 — Configure CI
- **Objective:** Automated checks before merge.
- **Scope:** GitHub Actions: formatting and linting (Python + TypeScript), unit tests, schema validation of `contracts/` and datasets, OpenAPI lint, secret scanning/dependency audit.
- **Deliverables:** `.github/workflows/ci.yml`; required checks enabled on `main`.
- **Acceptance criteria:** CI runs on every PR; a deliberately failing test blocks merge.
- **Dependencies:** M08.2, M08.3.
- **Priority:** High · **Owner:** M3 · **Sprint:** S1 · **Label:** `devops`

### M08.6 · AMA-59 — Prepare staging/demo deployment
- **Objective:** A stable environment for demo and evaluation.
- **Scope:** Deployment target appropriate for an academic project (single VM or free/cheap PaaS); Docker Compose based deployment; secrets; backup of demo data; deployment guide.
- **Deliverables:** Deployment config in `infra/`; deployment guide.
- **Acceptance criteria:** Demo environment reachable and reproducible from the guide.
- **Dependencies:** M06.7, M08.4.
- **Priority:** Low (optional, only if time allows) · **Owner:** M3 · **Sprint:** Later · **Label:** `devops`

### M08.7 · AMA-60 — Prepare academic report and final demo
- **Objective:** Deliver the final report, presentation and reproducibility package.
- **Scope:** System overview, methodology, experiments (from M07), limitations, future work; demo script and backup recording; reproducibility instructions; final consolidation of technical docs.
- **Deliverables:** Final report; slides; demo script/video; reproducibility checklist.
- **Acceptance criteria:** Every reported number traces to `eval/results/`; demo runs from the documented setup.
- **Dependencies:** M07.8, M08.6.
- **Priority:** High · **Owner:** ALL · **Sprint:** Later · **Label:** `docs`

---

## Summary

| Epic | Tasks | Highest | Low (optional) | Suggested S0/S0–S1 |
|---|---|---|---|---|
| AMA-2 Data Collection & Dataset | 5 | 2 | 0 | M01.1, M01.3 |
| AMA-3 Knowledge Base Engineering | 5 | 0 | 0 | — |
| AMA-4 OCR & Image Understanding | 4 | 1 | 1 | M03.2 |
| AMA-5 RAG System | 11 | 2 | 0 | M04.1, M04.11 |
| AMA-6 AI Diagnostic Agent & Safety | 7 | 2 | 0 | M05.2, M05.3 |
| AMA-7 Backend & Frontend Application | 8 | 3 | 1 | M06.1, M06.2, M06.3 |
| AMA-8 Testing & AI Evaluation | 11 | 3 | 1 | M07.1, M07.11 |
| AMA-9 Infrastructure, Deployment & Documentation | 7 | 3 | 1 | M08.1, M08.2, M08.3 |
| **Total** | **58** | **16** | **4** | **15** |

### IR pipeline ownership (v0.2)

| Layer | Tasks | Owner |
|---|---|---|
| Text processing + lexical retrieval | M04.7, M04.3 | M1 |
| Chunking (RQ4) | M02.3 | M1 |
| Dense retrieval + embedding selection | M04.2, M04.8 | M2 |
| Cross-encoder reranking (RQ3) | M04.10 | M2 |
| Agentic interactive retrieval (RQ5) | M05.7 | M2 |
| Query understanding (RQ2) | M04.9 | M3 |
| Hybrid fusion (RQ1) | M04.4 | M3 |
| Grounded generation (RQ6) | M04.5 | M3 |
| Test collection, qrels, retrieval experiments | M07.10, M07.3 | M1 coordinates, ALL |
| Team spike, related work | M04.11, M07.11 | ALL |
