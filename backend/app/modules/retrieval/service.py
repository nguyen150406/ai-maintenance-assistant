"""Retrieval facade over the measured system of data/pipeline (eval/systems/current-best.yaml).

`understand` reads slots with rules and the vocabulary (standard library only). `search` runs the retrieval
system on the newest index of data/indexes; it needs the `rag` extra and loads its models once, in `warm()`.
"""

from __future__ import annotations

import json
import logging
import re
import threading
import time
from pathlib import Path

from app.core.pipeline import analyze, detect, steps
from app.core.types import HistoryItem, SlotName, Slots
from app.modules.retrieval.interface import (
    Filters,
    RetrievalError,
    RetrievalTrace,
    RetrievedSection,
    SearchResult,
    Understanding,
)

log = logging.getLogger(__name__)
SLOTS: tuple[SlotName, ...] = ("category_id", "brand_id", "model_id", "error_code_id")
MAX_SYMPTOMS = 3


def _rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _pattern(phrase: str) -> tuple[str, re.Pattern]:
    low = analyze.normalize(phrase)
    return low, re.compile(rf"(?<!\w){re.escape(analyze.fold(low))}(?!\w)")


def _says(low: str, folded: str, phrase: str, pattern: re.Pattern) -> bool:
    """The text has the phrase, typed with exactly its accents or with none ("mát" must not match "mất")."""
    return any(low[m.start() : m.end()] in (phrase, m.group()) for m in pattern.finditer(folded))


class PipelineRetriever:
    def __init__(self, vocab_dir: Path, system_file: Path, indexes_dir: Path, api_key: str):
        self.vocab = detect.Vocab(vocab_dir)
        self.system_file, self.indexes_dir, self.api_key = system_file, indexes_dir, api_key
        self._symptoms = []  # (symptom_id, category_id, phrases)
        for s in _rows(vocab_dir / "symptoms.jsonl"):
            names = [*s["label"].values(), *(p for group in s.get("synonyms", {}).values() for p in group)]
            words = "|".join(re.escape(w) for w in detect.CATEGORY_WORDS.get(s["category_id"], ()))
            bare = []
            for name in names:  # "Máy giặt không vắt" -> also "không vắt"
                low = analyze.normalize(name)
                hit = re.match(rf"(?:{words})\s+", analyze.fold(low)) if words else None
                bare += [low, low[hit.end() :]] if hit else [low]
            self._symptoms.append(
                (s["symptom_id"], s["category_id"], [_pattern(p) for p in dict.fromkeys(bare)])
            )
        self._system = None
        self._cards: dict[str, dict] = {}
        self.status = "degraded"  # until warm() has loaded the index and the models
        # ponytail: one search at a time (tokenizers and MPS are not thread-safe); a model server later
        self._lock = threading.Lock()

    # ------------------------------------------------------------------ understanding
    def understand(self, text: str, slots: Slots, known: Slots | None = None) -> Understanding:
        """New facts of this message on top of `slots`; what the user confirmed stays. `known`: the
        device and brand that the message is read with, when they are not in `slots`."""
        device = {n: getattr(known or slots, n) for n in ("category_id", "brand_id")}
        found = dict(detect.slot_filters(text, self.vocab, device) or {})
        if code := found.get("error_code_id"):
            category = code.split(":")[1]
            if found.get("category_id", slots.category_id or category) == category:
                found.setdefault("category_id", category)
        if model := found.get("model_id"):
            entry = next(m for m, _ in self.vocab.models if m["model_id"] == model)
            found.setdefault("category_id", entry["category_id"])
        found = {k: v for k, v in found.items() if k not in slots.confirmed}
        merged = slots.model_copy(update=found)
        low = analyze.normalize(text)
        folded = analyze.fold(low)
        symptoms = [
            sid
            for sid, category, phrases in self._symptoms
            if category == merged.category_id and any(_says(low, folded, p, rx) for p, rx in phrases)
        ]
        merged = merged.model_copy(
            update={"symptom_ids": list(dict.fromkeys([*slots.symptom_ids, *symptoms]))[:MAX_SYMPTOMS]}
        )
        return Understanding(
            slots=merged,
            language=steps.reply_language(text),
            normalized_query=" ".join(text.split()),
            missing_slots=[k for k in SLOTS if not getattr(merged, k)],
        )

    def rewrite(self, query: str, history: list[HistoryItem], slots: Slots, use_llm: bool) -> str:
        return query  # accents are restored in search; LLM rewriting: eval/EXPERIMENTS.md, A3

    # ------------------------------------------------------------------ search
    def warm(self) -> None:
        """Load the index and the models once: in a thread at startup, or in the first search."""
        with self._lock:
            if self._system is not None:
                return
            try:
                self._system = self._load()
                self.status = "ok"
            except (Exception, SystemExit) as e:  # the pipeline exits when no index is built
                self.status = "down"
                log.exception("retrieval cannot start")
                raise RetrievalError(f"retrieval cannot start: {e}") from e

    def _load(self):
        from pipeline.evaluate import System, load_system
        from pipeline.models import Embedder
        from pipeline.search import Index, latest

        index = Index(latest(self.indexes_dir))

        class IndexEmbedder(Embedder):
            """The passage vectors come from the index when it was built with the same model."""

            def encode_passages(self, texts):
                emb = index.manifest["embedding"]
                same = (emb["model"], emb["revision"]) == (self.model, self.revision)
                return index.vectors if same else super().encode_passages(texts)

        cfg = load_system(self.system_file) | {"filters": "slots"}  # the session's slots
        for key in ("rerank", "rerank2", "rerank3"):
            if str((cfg.get(key) or {}).get("model", "")).startswith("claude-"):
                if self.api_key:
                    cfg[key] |= {"timeout": 5, "retries": 0, "fallback": True}
                else:
                    del cfg[key]
        system = System(
            cfg, index, make_embedder=lambda **kw: IndexEmbedder(**kw, cache=None), rerank_cache=False
        )
        for _, stage in system.stages:
            if hasattr(stage, "llm"):
                import anthropic

                stage.llm.client = anthropic.Anthropic(api_key=self.api_key, timeout=5, max_retries=0)
        for card in _rows(index.path / "cards.jsonl"):
            for cause in card["causes"]:
                self._cards[cause["section_id"]] = cause
        return system

    def search(self, query: str, filters: Filters, k: int = 10, round: int = 0) -> SearchResult:
        self.warm()
        system = self._system
        started = time.monotonic()
        slots = {name: value for name in SLOTS if (value := getattr(filters, name))}
        with self._lock:
            before = sum(getattr(s, "fallbacks", 0) for _, s in system.stages)
            ranked = system.run({"query_id": "app", "text": query, **slots})[:k]
            skipped = sum(getattr(s, "fallbacks", 0) for _, s in system.stages) > before
            restored = system.rewrites.pop("app", None)
        return SearchResult(
            sections=[self._section(sid, rank, score) for rank, (sid, score) in enumerate(ranked, 1)],
            trace=RetrievalTrace(
                round=round,
                query=query,
                rewritten_query=restored,
                filters=filters,
                index_version=system.index.manifest["index_version"],
                config_hash=system.index.manifest["config_hash"],
                top=[(sid, float(score)) for sid, score in ranked],
                latency_ms={"total": int((time.monotonic() - started) * 1000)},
                degraded=["rerank_skipped"] if skipped else [],
            ),
        )

    def sections(self, section_ids: list[str]) -> list[RetrievedSection]:
        """Sections by id, for a later turn. One that left the index since then is skipped."""
        self.warm()
        known = [sid for sid in section_ids if sid in self._system.index.sections]
        return [self._section(sid, rank, 0.0) for rank, sid in enumerate(known, 1)]

    def _section(self, section_id: str, rank: int, score: float) -> RetrievedSection:
        index = self._system.index
        data = index.section(section_id, rank, float(score), {})
        source = index.sources[data["document_id"]]
        brands = source["brand_ids"]
        if data["source_type"] == "curated_repair_card":
            # The team's cards are summaries: the user is shown the published source they were written from.
            cause = self._cards[section_id]
            evidence = [e for s in cause["steps"] for e in s.get("evidence", [])] + cause["evidence"]
            source = next(
                index.sources[e["document_id"]] for e in evidence if e["document_id"] in index.sources
            )
            data |= {"document_id": source["source_id"], "page": None}
            data |= {key: source[key] for key in ("title", "url", "source_type", "trust_level")}
        return RetrievedSection(**data, brand_ids=brands, publisher=source["publisher"])
