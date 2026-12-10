"""AMA-39: query an index version from the files (BM25 or dense), return sections with provenance.

A quick check of the KB, not the retrieval module: fusion, rewriting and reranking live in backend retrieval.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .analyze import analyzer
from .build import analyzer_spec
from .common import INDEXES, read_jsonl


def latest(out: Path = INDEXES) -> Path:
    built = sorted((p for p in out.glob("kb-*") if (p / "manifest.json").exists()),
                   key=lambda p: json.loads((p / "manifest.json").read_text())["created_at"])
    if not built:
        raise SystemExit("no index built yet; run `pipeline build`")
    return built[-1]


def matches(chunk: dict, category: str | None, brand: str | None, model: str | None) -> bool:
    """Model filter rule (data-knowledge-base.md B5): an empty brand or model list means 'all'."""
    return ((not category or category in chunk["category_ids"])
            and (not brand or not chunk["brand_ids"] or brand in chunk["brand_ids"])
            and (not model or not chunk["model_ids"] or model in chunk["model_ids"]))


class Index:
    def __init__(self, path: Path):
        import bm25s

        self.path = path
        self.manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
        self.chunks = read_jsonl(path / "chunks.jsonl")
        self.sections = {s["section_id"]: s for s in read_jsonl(path / "sections.jsonl")}
        self.sources = {s["source_id"]: s for s in read_jsonl(path / "sources.jsonl")}
        self.bm25 = bm25s.BM25.load(str(path / "bm25"))
        self.analyze = analyzer(analyzer_spec(self.manifest))  # the analyzer the index was built with
        emb = path / "embeddings.npy"
        self.vectors = np.load(emb) if emb.exists() else None
        self._model = None

    def encode_query(self, query: str) -> np.ndarray:
        from sentence_transformers import SentenceTransformer

        emb, dense = self.manifest["embedding"], self.manifest["config"]["dense"]
        if self._model is None:
            self._model = SentenceTransformer(emb["model"], revision=emb["revision"], device="cpu")
        return self._model.encode(dense["query_prefix"] + query, normalize_embeddings=True)

    def search(self, query: str, mode: str = "bm25", k: int = 5, category=None, brand=None, model=None,
               query_vector: np.ndarray | None = None) -> list[dict]:
        if mode == "bm25":
            scores = self.bm25.get_scores(self.analyze(query))
        elif mode == "dense":
            if self.vectors is None:
                raise SystemExit(f"{self.path.name} has no embeddings (dense disabled in its config)")
            qv = query_vector if query_vector is not None else self.encode_query(query)
            scores = self.vectors @ qv
        else:
            raise ValueError(mode)
        mask = np.array([matches(c, category, brand, model) for c in self.chunks])
        best: dict[str, tuple[float, dict]] = {}
        for i in np.argsort(-scores):
            if len(best) >= k or (mode == "bm25" and scores[i] <= 0):
                break
            c = self.chunks[i]
            if mask[i] and c["section_id"] not in best:  # MaxP: a section scores as its best chunk (D2)
                best[c["section_id"]] = (float(scores[i]), c)
        out = []
        for rank, (sid, (score, c)) in enumerate(best.items(), 1):
            sec, src = self.sections[sid], self.sources[c["document_id"]]
            out.append({"rank": rank, "score": round(score, 4), "section_id": sid, "chunk_id": c["chunk_id"],
                        "document_id": c["document_id"], "heading_path": sec["heading_path"],
                        "page": sec.get("page_start"), "title": src["title"], "url": src["url"],
                        "source_type": src["source_type"], "trust_level": src["trust_level"],
                        "text": sec["text"], "index_version": self.manifest["index_version"]})
        return out


def run(query: str, version: str | None, mode: str, k: int, category, brand, model) -> int:
    index = Index(INDEXES / version if version else latest())
    hits = index.search(query, mode, k, category, brand, model)
    print(f"{index.manifest['index_version']} · {mode} · {len(hits)} sections")
    for h in hits:
        where = " > ".join(h["heading_path"][1:]) or "(top)"
        page = f" p.{h['page']}" if h["page"] else ""
        print(f"{h['rank']:>2}. {h['score']:.3f}  {h['section_id']}  [{h['source_type']}, {h['trust_level']}]\n"
              f"    {h['title']} — {where}{page}\n    {h['url']}\n    {h['text'][:160].replace(chr(10), ' ')}…")
    return 0
