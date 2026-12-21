"""AMA-42: lexical retrieval baselines over the chunks of an index version, and the metadata filter.

- BM25 (bm25s, Lucene variant) with tunable k1 and b, and a TF-IDF cosine baseline (scikit-learn), both over any
  analyzer of AMA-64. `pipeline build` stores the configured BM25 in the index version; search rebuilds them in
  memory (well under a second for ~1.4k chunks), so experiments vary the analyzer and parameters without a new build.
- `allowed` applies the B5 filter (data-knowledge-base.md) plus the source-type filter of the retrieval contract.
"""
from __future__ import annotations

from collections.abc import Callable

import numpy as np

from .analyze import analyzer

FILTER_KEYS = ("category_id", "brand_id", "model_id", "error_code_id", "source_types")


def allowed(chunk: dict, filters: dict | None) -> bool:
    """B5: an empty brand or model list means the source covers all; an error code implies its brand and category."""
    f = {k: v for k, v in (filters or {}).items() if v}
    if unknown := set(f) - set(FILTER_KEYS):
        raise ValueError(f"unknown filter {sorted(unknown)}")
    category, brand = f.get("category_id"), f.get("brand_id")
    if "error_code_id" in f:  # "<brand>:<category>:<code>" (vocab/error_codes.jsonl)
        code_brand, code_category, _ = f["error_code_id"].split(":", 2)
        if (brand and brand != code_brand) or (category and category != code_category):
            return False
        brand, category = code_brand, code_category
    return ((not category or category in chunk["category_ids"])
            and (not brand or not chunk["brand_ids"] or brand in chunk["brand_ids"])
            and (not f.get("model_id") or not chunk["model_ids"] or f["model_id"] in chunk["model_ids"])
            and (not f.get("source_types") or chunk["source_type"] in f["source_types"]))


class BM25:
    def __init__(self, chunks: list[dict], analyzer_spec: str | Callable = "v1", k1: float = 1.5, b: float = 0.75):
        import bm25s
        from bm25s.tokenization import Tokenized

        self.analyze = analyzer_spec if callable(analyzer_spec) else analyzer(analyzer_spec)
        docs = [self.analyze(c["text"]) for c in chunks]
        self.vocab = {t: i for i, t in enumerate(sorted({t for d in docs for t in d}))}  # sorted: same files every build
        self.model = bm25s.BM25(k1=k1, b=b)
        self.model.index(Tokenized(ids=[[self.vocab[t] for t in d] for d in docs], vocab=self.vocab),
                         show_progress=False)

    def scores(self, query: str) -> np.ndarray:
        ids = [self.vocab[t] for t in self.analyze(query) if t in self.vocab]
        return self.model.get_scores(ids) if ids else np.zeros(self.model.scores["num_docs"])


class TfIdf:
    """Cosine between l2-normalised TF-IDF vectors (sublinear tf, smoothed idf)."""

    def __init__(self, chunks: list[dict], analyzer_spec: str | Callable = "v1"):
        from sklearn.feature_extraction.text import TfidfVectorizer

        self.vectorizer = TfidfVectorizer(analyzer=analyzer_spec if callable(analyzer_spec) else analyzer(analyzer_spec), sublinear_tf=True, lowercase=False)
        self.matrix = self.vectorizer.fit_transform([c["text"] for c in chunks])

    def scores(self, query: str) -> np.ndarray:
        return (self.matrix @ self.vectorizer.transform([query]).T).toarray().ravel()
