# ADR-0006: Local CPU models for embeddings, reranking and OCR, behind adapters

- **Status:** Proposed
- **Date:** 2026-11-29
- **Jira:** AMA-16 (models chosen in AMA-37, AMA-67, AMA-26)
- **Update 2026-12-20:** embeddings stay local (`intfloat/multilingual-e5-small`), and so does the cross-encoder reranker (mMiniLM, top 50). Two exceptions were decided later and go through the LLM adapter (ADR-0005), not a local model: the top 20 are reranked by Claude Haiku 5.5 (current-best `k6-haiku-n20`, 2026-12-18), and **OCR uses Claude Haiku 5.5 vision** (AMA-26, 2026-12-20: 33/35 printed targets vs PaddleOCR 30/35 on a 15-image smoke test labelled by Claude, not yet member-verified). Option 1's drawbacks then apply to those two: user photos leave the device, so the upload flow asks the user to confirm.

## Context

Dense retrieval (RQ1), cross-encoder reranking (RQ3) and OCR (FR-03) need pretrained models. The project has no paid GPU hosting. NFR-06 asks for retrieval p95 ≤ 2 s on a laptop CPU. Fine-tuning is out of scope (requirements §2). Experiments compare several models, so swapping a model must be cheap.

## Options considered

1. **Hosted APIs** for embeddings, reranking and OCR: no local compute, but cost, rate limits, data leaving the machine, and model versions that can change under us (bad for reproducibility).
2. **Local pretrained models on CPU** (sentence-transformers / ONNX, a small multilingual cross-encoder, an OCR engine) behind small adapters.
3. **Local models on GPU:** faster, but team laptops and the demo host cannot be assumed to have a GPU.

## Decision

Option 2. Each capability has an adapter interface (`Embedder`, `Reranker`, `OcrEngine`) with a real implementation and a mock.
- Model IDs and revisions are pinned in config.
- Weights are cached in a Docker volume (HF cache), never in git.
- Models load lazily at startup and are reported by `/health/ready`.
- Document embeddings are computed offline by the KB pipeline. Only query embeddings are computed online.
- GPU use is allowed for offline batch jobs (embedding the corpus) if a member has one. Results must not depend on it.

## Consequences

- Reproducible, offline-capable experiments, and no per-call cost.
- CPU latency limits reranker size and depth (`RERANK_TOP_K`). RQ3 reports the latency trade-off.
- The backend image is larger, and the first start downloads weights. This is documented in the setup guide (AMA-31).
