"""AMA-39/AMA-42: query an index version from the files and return sections in the shape of the retrieval contract.

Modes: `bm25` and `tfidf` (lexical, AMA-42) and `dense`. Fusion, rewriting and reranking belong to the retrieval
module; this is the KB-side baseline that experiments and the pooling of AMA-62 run on.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .build import analyzer_spec
from .common import INDEXES, read_jsonl
from .lexical import BM25, TfIdf, allowed


def latest(out: Path = INDEXES) -> Path:
    built = sorted((p for p in out.glob("kb-*") if "+" not in p.name and (p / "manifest.json").exists()),  # +: eval-only
                   key=lambda p: json.loads((p / "manifest.json").read_text())["created_at"])
    if not built:
        raise SystemExit("no index built yet; run `pipeline build`")
    return built[-1]


class Index:
    def __init__(self, path: Path):
        self.path = path
        self.manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
        self.chunks = read_jsonl(path / "chunks.jsonl")
        self.sections = {s["section_id"]: s for s in read_jsonl(path / "sections.jsonl")}
        self.sources = {s["source_id"]: s for s in read_jsonl(path / "sources.jsonl")}
        emb = path / "embeddings.npy"
        self.vectors = np.load(emb) if emb.exists() else None
        self._model = None
        self._lexical: dict[tuple, BM25 | TfIdf] = {}

    def lexical(self, mode: str = "bm25", analyzer: str | None = None, k1: float | None = None,
                b: float | None = None, texts: tuple[str, list[str]] | None = None) -> BM25 | TfIdf:
        """A lexical retriever over this version's chunks. Defaults (analyzer, k1, b) come from the version's config,
        so the default BM25 scores equal those of the stored `bm25/` index. `texts` = (name, one text per chunk)
        indexes that text instead of the chunks' own (C3: the chunk followed by its translation)."""
        lex = self.manifest["config"].get("lexical", {})
        spec = analyzer or analyzer_spec(self.manifest)
        key = (mode, spec, texts[0] if texts else "") + \
            ((k1 or lex.get("k1", 1.5), b or lex.get("b", 0.75)) if mode == "bm25" else ())
        if key not in self._lexical:
            chunks = [{"text": t} for t in texts[1]] if texts else self.chunks
            self._lexical[key] = BM25(chunks, spec, *key[3:]) if mode == "bm25" else TfIdf(chunks, spec)
        return self._lexical[key]

    def encode_query(self, query: str) -> np.ndarray:
        from sentence_transformers import SentenceTransformer

        emb, dense = self.manifest["embedding"], self.manifest["config"]["dense"]
        if self._model is None:
            self._model = SentenceTransformer(emb["model"], revision=emb["revision"], device="cpu")
        return self._model.encode(dense["query_prefix"] + query, normalize_embeddings=True)

    def scores(self, query: str, mode: str = "bm25", query_vector: np.ndarray | None = None, **params) -> np.ndarray:
        if mode in ("bm25", "tfidf"):
            return self.lexical(mode, **params).scores(query)
        if mode == "dense":
            if self.vectors is None:
                raise SystemExit(f"{self.path.name} has no embeddings (dense disabled in its config)")
            return self.vectors @ (query_vector if query_vector is not None else self.encode_query(query))
        raise ValueError(f"unknown mode {mode!r}")

    def rank(self, scores: np.ndarray, k: int, filters: dict | None = None, positive: bool = True) -> list[tuple]:
        """Best chunk per section (MaxP, D2) after the filter: [(section_id, score)] in rank order."""
        best: dict[str, float] = {}
        for i in np.argsort(-scores, kind="stable"):
            if len(best) >= k or (positive and scores[i] <= 0):
                break
            c = self.chunks[i]
            if c["section_id"] not in best and allowed(c, filters):
                best[c["section_id"]] = float(scores[i])
        return list(best.items())

    def section(self, section_id: str, rank: int, score: float, stage_scores: dict[str, float]) -> dict:
        """One RetrievedSection of the retrieval contract (module-interfaces.md §5)."""
        sec = self.sections[section_id]
        src = self.sources[sec["document_id"]]
        return {"section_id": section_id, "document_id": sec["document_id"], "rank": rank, "score": round(score, 4),
                "stage_scores": {k: round(v, 4) for k, v in stage_scores.items()}, "title": src["title"],
                "heading_path": sec["heading_path"], "page": sec.get("page_start"), "url": src["url"],
                "source_type": src["source_type"], "trust_level": src["trust_level"], "text": sec["text"]}

    def search(self, query: str, mode: str = "bm25", k: int = 5, filters: dict | None = None,
               query_vector: np.ndarray | None = None, **params) -> list[dict]:
        scores = self.scores(query, mode, query_vector, **params)
        stage = "dense" if mode == "dense" else "lexical"
        ranked = self.rank(scores, k, filters, positive=mode != "dense")
        return [self.section(sid, r, s, {stage: s}) for r, (sid, s) in enumerate(ranked, 1)]


def run(query: str, version: str | None, mode: str, k: int, filters: dict, params: dict) -> int:
    index = Index(INDEXES / version if version else latest())
    hits = index.search(query, mode, k, filters, **{p: v for p, v in params.items() if v is not None})
    print(f"{index.manifest['index_version']} · {mode} · {len(hits)} sections")
    for h in hits:
        where = " > ".join(h["heading_path"][1:]) or "(top)"
        page = f" p.{h['page']}" if h["page"] else ""
        print(f"{h['rank']:>2}. {h['score']:.3f}  {h['section_id']}  [{h['source_type']}, {h['trust_level']}]\n"
              f"    {h['title']} — {where}{page}\n    {h['url']}\n    {h['text'][:160].replace(chr(10), ' ')}…")
    return 0
