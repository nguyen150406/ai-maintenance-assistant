"""AMA-30: embedding and reranking models for retrieval experiments, with the prompts each model card asks for and
disk caches, so every passage is encoded and every (query, passage) pair is scored once per model version.

Caches live in eval/cache/ (git-ignored). Their keys include the model revision (commit hash) and every setting that
changes the output (prompt, max length), so a stale vector can never be reused by mistake.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from .common import DATA

CACHE = DATA.parent / "eval" / "cache"
WEB_SEARCH = "Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:"
# Query and passage prompts from each model card. A wrong prompt does not fail, it silently lowers the scores.
EMBEDDERS = {
    "intfloat/multilingual-e5-small": {"query": "query: ", "passage": "passage: "},
    "intfloat/multilingual-e5-base": {"query": "query: ", "passage": "passage: "},
    "intfloat/multilingual-e5-large": {"query": "query: ", "passage": "passage: "},
    "intfloat/multilingual-e5-large-instruct": {"query": WEB_SEARCH + " ", "passage": ""},
    "BAAI/bge-m3": {"query": "", "passage": ""},
    "Alibaba-NLP/gte-multilingual-base": {"query": "", "passage": "", "trust_remote_code": True},
    "Qwen/Qwen3-Embedding-0.6B": {"query": WEB_SEARCH, "passage": ""},
    "google/embeddinggemma-300m": {"query": "task: search result | query: ", "passage": "title: none | text: "},
}


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def device(name: str = "auto") -> str:
    if name != "auto":
        return name
    import torch

    if torch.cuda.is_available():
        return "cuda"
    return "mps" if torch.backends.mps.is_available() else "cpu"


def revision_of(model: str, revision: str | None) -> str:
    """The commit actually loaded: the pinned revision, else the one the local Hugging Face cache resolved."""
    if revision and len(revision) == 40:
        return revision
    from huggingface_hub import snapshot_download

    return Path(snapshot_download(model, revision=revision, local_files_only=True)).name


def slug(model: str, revision: str, settings: str) -> str:
    return f"{model.replace('/', '--')}@{revision[:12]}-{sha(settings)[:8]}"


class Embedder:
    """encode_queries() is never cached (it is part of query latency); encode_passages() is."""

    def __init__(self, model: str, revision: str | None = None, query_prefix: str | None = None,
                 passage_prefix: str | None = None, max_seq_length: int | None = None, batch_size: int = 16,
                 device_name: str = "auto", cache: Path | None = CACHE / "embeddings", encoder=None):
        spec = EMBEDDERS.get(model, {})
        self.model, self.batch_size, self.cache = model, batch_size, cache
        self.query_prefix = spec.get("query", "") if query_prefix is None else query_prefix
        self.passage_prefix = spec.get("passage", "") if passage_prefix is None else passage_prefix
        self.max_seq_length, self.device = max_seq_length, device_name
        self._encode = encoder  # tests: texts -> vectors
        self.revision = revision if encoder else None
        if encoder is None:
            from sentence_transformers import SentenceTransformer

            self.device = device(device_name)
            self._st = SentenceTransformer(model, revision=revision, device=self.device,
                                           trust_remote_code=spec.get("trust_remote_code", False))
            if max_seq_length:
                self._st.max_seq_length = max_seq_length
            self.max_seq_length = self._st.max_seq_length
            self.revision = revision_of(model, revision)
            card = (getattr(self._st, "prompts", None) or {}).get("query")
            if card and card.strip() != self.query_prefix.strip():
                print(f"warning: {model} ships query prompt {card!r}, config uses {self.query_prefix!r}")
            self._encode = lambda texts: self._st.encode(texts, batch_size=batch_size, normalize_embeddings=True,
                                                         convert_to_numpy=True)

    def encode_queries(self, texts: list[str]) -> np.ndarray:
        return np.asarray(self._encode([self.query_prefix + t for t in texts]), dtype=np.float32)

    def encode_passages(self, texts: list[str]) -> np.ndarray:
        texts = [self.passage_prefix + t for t in texts]
        keys = [sha(t) for t in texts]
        folder = self.cache / slug(self.model, self.revision, f"{self.passage_prefix}|{self.max_seq_length}") \
            if self.cache else None
        known: dict[str, np.ndarray] = {}
        if folder and (folder / "keys.json").exists():
            old = np.load(folder / "vectors.npy")
            known = dict(zip(json.loads((folder / "keys.json").read_text()), old))
        todo = sorted({k: t for k, t in zip(keys, texts) if k not in known}.items())
        if todo:
            new = np.asarray(self._encode([t for _, t in todo]), dtype=np.float32)
            known.update(zip([k for k, _ in todo], new))
            if folder:
                folder.mkdir(parents=True, exist_ok=True)
                (folder / "keys.json").write_text(json.dumps(list(known)))
                np.save(folder / "vectors.npy", np.stack(list(known.values())))
                (folder / "meta.json").write_text(json.dumps(
                    {"model": self.model, "revision": self.revision, "passage_prefix": self.passage_prefix,
                     "max_seq_length": self.max_seq_length, "device": self.device}, indent=2))
        return np.stack([known[k] for k in keys])

    def truncated(self, texts: list[str]) -> int | None:
        """How many passages are longer than the model reads (their tail is ignored)."""
        if not hasattr(self, "_st"):
            return None
        tok = self._st.tokenizer
        return sum(len(tok(self.passage_prefix + t)["input_ids"]) > self.max_seq_length for t in texts)


class Reranker:
    """Cross-encoder scores of (query, passage) pairs. Templates wrap the texts for models that need a prompt."""

    def __init__(self, model: str, revision: str | None = None, max_length: int = 512, batch_size: int = 16,
                 query_template: str = "{text}", passage_template: str = "{text}", device_name: str = "auto",
                 cache: Path | None = CACHE / "rerank", scorer=None):
        self.model, self.max_length, self.device = model, max_length, device_name
        self.query_template, self.passage_template = query_template, passage_template
        self._score = scorer  # tests: list of (query, passage) -> scores
        self.revision = revision if scorer else None
        self.hits = 0
        if scorer is None:
            from sentence_transformers import CrossEncoder

            self.device = device(device_name)
            ce = CrossEncoder(model, revision=revision, max_length=max_length, device=self.device)
            self.revision = revision_of(model, revision)
            self._score = lambda pairs: ce.predict(pairs, batch_size=batch_size, show_progress_bar=False)
        self.path = cache / (slug(model, self.revision, f"{max_length}|{query_template}|{passage_template}")
                             + ".jsonl") if cache else None
        self.known: dict[str, float] = {}
        if self.path and self.path.exists():
            for line in self.path.read_text().splitlines():
                row = json.loads(line)
                self.known[row["k"]] = row["s"]

    def score(self, query: str, passages: list[str]) -> list[float]:
        q = self.query_template.format(text=query)
        pairs = [(q, self.passage_template.format(text=p)) for p in passages]
        keys = [sha(a + "\0" + b) for a, b in pairs]
        todo = [(k, p) for k, p in zip(keys, pairs) if k not in self.known]
        self.hits += len(pairs) - len(todo)
        if todo:
            scores = [float(s) for s in self._score([p for _, p in todo])]
            self.known.update(zip([k for k, _ in todo], scores))
            if self.path:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                with self.path.open("a") as f:
                    f.writelines(json.dumps({"k": k, "s": s}) + "\n" for (k, _), s in zip(todo, scores))
        return [self.known[k] for k in keys]
