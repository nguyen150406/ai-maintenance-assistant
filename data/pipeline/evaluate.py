"""AMA-30: reproducible retrieval evaluation (evaluation-plan.md sections 5, 6 and 9).

    eval     run systems described by YAML files (eval/systems/) on a split or query variant, write TREC run files,
             score them against the qrels, overall and per stratum, and store what is needed to reproduce them
    compare  paired randomization test with Holm correction, bootstrap CI, win/tie/loss and the minimum detectable
             effect of each system against a baseline

Results: eval/results/<experiment>/{runs/<split>/<tag>-<index_version>.run, <tag>.<split>.json, summary.csv, compare-*.md}.
A system is first-stage retrievers (bm25, tfidf, dense) -> fusion (rrf or cc) -> optional cross-encoder rerank, with
optional filters; scores of chunks map to sections by MaxP (D2), so every system is judged on the same qrels (D1).

Options for the language gap and for queries typed without diacritics (eval/README.md, "System files"):
`split: language` (one ranking per chunk language), `center: language` and `folded: true` on a dense retriever,
`translate:` on a lexical retriever, and `query: {restore: ...}` for the whole system.
"""
from __future__ import annotations

import csv
import datetime as dt
import importlib.metadata
import json
import math
import os
import platform
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import yaml

from . import benchmark
from .analyze import fold, unaccented_vietnamese
from .common import DATA, INDEXES, sha256_file
from .detect import Vocab, crossing, detect, slot_filters
from .lexical import allowed
from .llm import LLMReranker
from .models import BigramRestorer, Embedder, Reranker, Restorer, Translator, sha
from .search import Index, latest
from .slots_llm import LLM_FILTERS, llm_filters

RESULTS = DATA.parent / "eval" / "results"
METRICS = ("ndcg@10", "recall@10", "strict_recall@10", "mrr@10", "p@5", "judged@10", "recall@20", "recall@50",
           "recall@100", "map@100", "xl_recall@10", "xl_recall@50", "p@10", "f1@10", "p@100", "f1@100")
DEEP = (20, 50, 100)  # first-stage recall: the ceiling of a reranker that reads the top N (K2)
STRATA = ("query_type", "language", "category")
CUT, MDE_Z = 10, 2.8  # z(0.975) + z(0.80): smallest true difference detected 80% of the time at alpha 0.05
EMBED_KEYS = ("model", "revision", "query_prefix", "passage_prefix", "max_seq_length", "batch_size")
RERANK_KEYS = ("model", "revision", "max_length", "batch_size", "query_template", "passage_template", "onnx_file")
SEQ2SEQ_KEYS = ("model", "revision", "max_length", "batch_size", "num_beams")


# ---- systems -------------------------------------------------------------------------------------------------------
def load_system(path: Path) -> dict:
    cfg = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    cfg.setdefault("name", Path(path).stem)
    cfg.setdefault("depth", 100)
    cfg.setdefault("filters", "none")
    if not cfg.get("retrievers"):
        raise SystemExit(f"{path}: a system needs at least one retriever")
    return cfg


def filters_for(cfg: dict, q: dict) -> dict | None:
    f = cfg.get("filters", "none")
    if f in (None, "none"):
        return None
    if f == "slots":  # the query's gold slots: the upper bound of slot extraction (RQ2)
        return {k: q[k] for k in benchmark.SLOTS if k in q} or None
    if f == "official":
        return benchmark.OFFICIAL
    if isinstance(f, dict):
        return f
    raise SystemExit(f"unknown filters {f!r}: none, slots, official or a filter dict")


def by_section(index: Index, scores: np.ndarray, depth: int, filters: dict | None, positive: bool,
               keep: np.ndarray | None = None) -> list[tuple]:
    """MaxP like Index.rank, keeping the winning chunk: [(section_id, score, chunk index)]. `keep` is a boolean mask
    over the chunks (L1: the chunks of one language)."""
    best: dict[str, tuple] = {}
    for i in np.argsort(-scores, kind="stable"):
        if len(best) >= depth or (positive and scores[i] <= 0):
            break
        c = index.chunks[i]
        if c["section_id"] not in best and (keep is None or keep[i]) and allowed(c, filters):
            best[c["section_id"]] = (float(scores[i]), int(i))
    return [(s, v[0], v[1]) for s, v in best.items()]


def fuse(rankings: list[list[tuple]], method: str = "rrf", k: int = 60, weights: list | None = None) -> list[tuple]:
    """rrf: sum of w / (k + rank). cc: convex combination of min-max normalised scores (Bruch et al.)."""
    fused: dict[str, float] = defaultdict(float)
    for w, ranking in zip(weights or [1.0] * len(rankings), rankings):
        if method == "rrf":
            for r, (sid, _, _) in enumerate(ranking, 1):
                fused[sid] += w / (k + r)
        elif method == "cc":
            vals = [s for _, s, _ in ranking]
            lo, hi = min(vals, default=0.0), max(vals, default=0.0)
            for sid, s, _ in ranking:
                fused[sid] += w * ((s - lo) / (hi - lo) if hi > lo else 1.0)
        else:
            raise SystemExit(f"unknown fusion {method!r}: rrf or cc")
    return sorted(fused.items(), key=lambda x: (-x[1], x[0]))


def boost(ranked: list[tuple], sections: set[str], bonus: float) -> list[tuple]:
    """R6 exact match: add `bonus` to the fused score of `sections`, adding those no retriever returned."""
    scores = dict(ranked)
    for sid in sections:
        scores[sid] = scores.get(sid, 0.0) + bonus
    return sorted(scores.items(), key=lambda x: (-x[1], x[0]))


def language_offsets(vectors: np.ndarray, langs: np.ndarray) -> np.ndarray:
    """L1, SHIFT without parallel pairs: per row, its language's centroid minus the mean of the centroids. Subtracting
    it puts every language around the same point, so a query stops preferring the passages written in its language."""
    mus = {lang: vectors[langs == lang].mean(axis=0) for lang in sorted(set(langs))}
    mu = np.mean(list(mus.values()), axis=0)
    return np.stack([mus[lang] - mu for lang in langs])


def unit(vectors: np.ndarray) -> np.ndarray:
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


class System:
    def __init__(self, cfg: dict, index: Index, make_embedder=Embedder, make_reranker=Reranker,
                 device_name: str = "auto", rerank_cache: bool = True, make_translator=Translator,
                 make_restorer=Restorer):
        self.cfg, self.index = cfg, index
        self.retrievers, self.models, self.truncated, self.devices = [], {}, {}, set()
        self.rewrites: dict[str, str] = {}  # query_id -> the restored query, when restoration changed it (Q2)
        self.translations: dict[str, str] = {}  # query_id -> the query in the other language (T1)
        texts = [c["text"] for c in index.chunks]
        langs = np.array([c["language"] for c in index.chunks])
        self.masks = [langs == lang for lang in sorted(set(langs))]
        for spec in cfg["retrievers"]:
            spec = dict(spec)
            mode = spec.pop("mode")
            if spec.get("split") not in (None, "language") or spec.get("center") not in (None, "language"):
                raise SystemExit("split and center take one value: language")
            r = {"mode": mode, "split": bool(spec.get("split"))}
            if mode == "dense":
                emb = make_embedder(**{k: spec[k] for k in EMBED_KEYS if k in spec}, device_name=device_name)
                r["emb"], r["vectors"] = emb, emb.encode_passages(texts)  # index time, not query latency
                offsets = float(spec.get("alpha", 1.0)) * language_offsets(r["vectors"], langs) \
                    if spec.get("center") else None
                if offsets is not None:
                    r["vectors"] = unit(r["vectors"] - offsets)
                if spec.get("folded"):  # Q2: a copy without diacritics of every chunk that has some, MaxP with it
                    rows = np.array([i for i, t in enumerate(texts) if benchmark.nodiac(t) != t])
                    folded = emb.encode_passages([benchmark.nodiac(texts[i]) for i in rows])
                    r["folded"] = (rows, folded if offsets is None else unit(folded - offsets[rows]))
                self.models[f"dense:{emb.model}"] = emb.revision
                self.truncated[emb.model] = emb.truncated(texts)
                self.devices.add(emb.device)
            elif mode in ("bm25", "tfidf"):
                r["params"] = {k: v for k, v in spec.items() if k in ("analyzer", "k1", "b")}
                if tr := spec.get("translate"):  # C3: index each chunk with its translation into the other language
                    mt = make_translator(**{k: tr[k] for k in SEQ2SEQ_KEYS if k in tr}, device_name=device_name)
                    other = mt.translate(texts, list(langs), tr.get("only"))
                    r["params"]["texts"] = (f"translate:{mt.model}@{mt.revision}",
                                            [t + "\n" + o if o else t for t, o in zip(texts, other)])
                    self.models[f"translate:{mt.model}"] = mt.revision
            else:
                raise SystemExit(f"unknown retriever mode {mode!r}: bm25, tfidf or dense")
            self.retrievers.append(r)
        self.restorer, self.restore_mode = None, None
        if rs := (cfg.get("query") or {}).get("restore"):  # Q2: restore diacritics on queries typed without them
            self.restore_mode = rs.get("mode", "fuse")
            if self.restore_mode not in ("fuse", "replace"):
                raise SystemExit("query.restore.mode: fuse or replace")
            if rs["model"] == BigramRestorer.model:  # from this index's chunks: no model to load
                self.restorer = BigramRestorer(texts, index.manifest["inputs"]["chunks"][:12])
            else:
                self.restorer = make_restorer(**{k: rs[k] for k in SEQ2SEQ_KEYS if k in rs}, device_name=device_name,
                                              **({} if rerank_cache else {"cache": None}))
            self.models[f"restore:{self.restorer.model}"] = self.restorer.revision
        self.query_translator = None
        if qt := (cfg.get("query") or {}).get("translate"):  # T1: the query in the other language, its rankings fused
            self.query_translator = make_translator(**{k: qt[k] for k in SEQ2SEQ_KEYS if k in qt},
                                                    device_name=device_name,
                                                    **({} if rerank_cache else {"cache": None}))
            self.translate_only = qt.get("only")  # translate only queries in this language (en or vi)
            self.models[f"query-translate:{self.query_translator.model}"] = self.query_translator.revision
        self.fusion = {"method": "rrf", "k": 60, "depth": 100, **cfg.get("fusion", {})}
        self.vocab = None
        self.lang = np.array([c.get("language") for c in index.chunks])  # Q3: chunk language (vi, en)
        if (cfg.get("adaptive") or cfg.get("boost") or cfg.get("langfusion")
                or cfg.get("filters") in ("detected", *LLM_FILTERS)):
            # R6, Q1, Q3: codes, models and slots named in the query (pipeline/detect.py)
            self.vocab = Vocab(index.path / "vocab")
            self.exact = defaultdict(set)  # error_code_id or model_id -> sections that state it
            for entries in self.vocab.codes.values():
                for e in entries:
                    self.exact[e["error_code_id"]] |= {x["section_id"] for x in e.get("evidence", [])
                                                       if x["section_id"] in index.sections}
            for c in index.chunks:
                for m in c["model_ids"]:
                    self.exact[m].add(c["section_id"])
        self.stages = []  # (key, model) in order; K5: each stage reorders the top of the previous one's ranking
        for key in ("rerank", "rerank2", "rerank3"):
            if rr := cfg.get(key):
                if rr["model"].startswith("claude-"):  # K6: listwise LLM reranker, one call per query
                    model = LLMReranker(rr["model"], rr.get("effort", "low"), rr.get("thinking"),
                                        **{k: rr[k] for k in ("timeout", "retries", "fallback") if k in rr},
                                        **({} if rerank_cache else {"cache": None}))
                else:
                    kw = {k: rr[k] for k in RERANK_KEYS if k in rr}
                    model = make_reranker(**kw, device_name=device_name, **({} if rerank_cache else {"cache": None}))
                self.stages.append((key, model))
                self.models[f"{key}:{model.model}"] = model.revision
                self.devices.add(model.device)
        self.reranker = self.stages[0][1] if self.stages else None

    def first_stage(self, text: str, filters: dict | None, depth: int, language: str | None = None) -> list:
        rankings = []
        for r in self.retrievers:
            if r["mode"] == "dense":
                vector = r["emb"].encode_queries([text])[0]
                scores = r["vectors"] @ vector
                if "folded" in r:
                    rows, folded = r["folded"]
                    scores[rows] = np.maximum(scores[rows], folded @ vector)
            else:
                scores = self.index.scores(text, r["mode"], **r["params"])
                if (lf := self.cfg.get("langfusion")) and language:  # Q3: other-language chunks: crossing words only
                    cross = crossing(text, self.vocab) if lf == "tokens" else ""
                    alt = self.index.scores(cross, r["mode"], **r["params"]) if cross else 0.0
                    scores = np.where(self.lang != language, alt, scores)
            for keep in (self.masks if r["split"] else [None]):  # L1: one ranking per language, fused like the others
                rankings.append(by_section(self.index, scores, depth, filters, r["mode"] != "dense", keep))
        return rankings

    def run(self, q: dict) -> list[tuple[str, float]]:
        if self.cfg.get("filters") in LLM_FILTERS:  # Q1 (AMA-131): slots from an LLM (pipeline/slots_llm.py)
            filters = llm_filters(q["text"], self.vocab, self.index.path / "vocab", self.cfg["filters"])
        else:
            filters = slot_filters(q["text"], self.vocab) if self.cfg.get("filters") == "detected" else filters_for(self.cfg, q)
        depth = max(self.fusion["depth"], self.cfg["depth"])
        texts = [q["text"]]
        restored = self.restorer.restore(q["text"]) if self.restorer else None
        if restored and restored != q["text"]:
            self.rewrites[q["query_id"]] = restored
            texts = [restored] if self.restore_mode == "replace" else [q["text"], restored]
        query = texts[-1]  # the restored query, when there is one
        if self.query_translator:
            lang = "vi" if fold(query.lower()) != query.lower() or unaccented_vietnamese(query) else "en"
            other = self.query_translator.translate([query], [lang], self.translate_only)[0].strip()
            if other:
                self.translations[q["query_id"]] = other
                texts = [*texts, other]
        texts = [*texts, *q.get("alternatives", ())]  # A3: rewrites of a corrective round (pipeline/crag.py)
        rankings = [r for t in texts for r in self.first_stage(t, filters, depth, q.get("language"))]
        found = detect(q["text"], self.vocab) if self.vocab else None
        weights = self.fusion.get("weights")
        if weights and len(weights) != len(rankings):
            raise SystemExit(f"{self.cfg.get('name', 'system')}: {len(weights)} fusion weights for {len(rankings)} rankings "
                             "(split, query.restore and query.translate add rankings)")
        if (a := self.cfg.get("adaptive")) and found and (found["model_ids"] or found["error_code_ids"] and (
                found["brand_ids"] or not a.get("require_brand"))):
            weights = a["weights"]  # R6: lean on BM25 when the query names a code or model
        if len(rankings) == 1:
            ranked = [(s, v) for s, v, _ in rankings[0]]
        else:
            ranked = fuse([r[: self.fusion["depth"]] for r in rankings], self.fusion["method"],
                          self.fusion["k"], weights)
        if (b := self.cfg.get("boost")) and found:
            # ponytail: boosted sections skip `filters`; check them with lexical.allowed if R6 runs with filters
            ranked = boost(ranked, {s for k in found["model_ids"] | found["error_code_ids"] for s in self.exact[k]},
                           b["bonus"])
        for key, _ in self.stages:  # the cross-encoders are multilingual: no translation
            ranked = self.rerank(query, ranked, rankings, key)
        return ranked[: self.cfg["depth"]]

    def rerank(self, query: str, ranked: list[tuple], rankings: list[list[tuple]], key: str = "rerank") -> list[tuple]:
        """Cross-encoder on the chunks that won each retriever for the top-N sections; a section keeps its best chunk
        score (MaxP). Whole sections are not reranked: the longest would be cut at max_length."""
        n = self.cfg[key].get("top_n", 20)
        chunks = defaultdict(set)
        for ranking in rankings:
            for sid, _, i in ranking:
                chunks[sid].add(i)
        model = dict(self.stages)[key]
        if isinstance(model, LLMReranker):  # one passage per section: its winning chunks, in index order
            texts = ["\n".join(self.index.chunks[i]["text"] for i in sorted(chunks[sid])) for sid, _ in ranked[:n]]
            order = model.rank(query, texts)
            return [(ranked[i][0], float(n - r)) for r, i in enumerate(order)] + ranked[n:]
        cands = [(sid, i) for sid, _ in ranked[:n] for i in sorted(chunks[sid])]
        scores = model.score(query, [self.index.chunks[i]["text"] for _, i in cands])
        best: dict[str, float] = {}
        for (sid, _), s in zip(cands, scores):
            best[sid] = max(best.get(sid, -math.inf), s)
        head = sorted(ranked[:n], key=lambda x: -best[x[0]])  # stable: fused order breaks ties
        return [(sid, best[sid]) for sid, _ in head] + ranked[n:]


# ---- metrics -------------------------------------------------------------------------------------------------------
def read_qrels(path: Path) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = defaultdict(dict)
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                qid, _, sid, grade = line.split()
                out[qid][sid] = int(grade)
    return out


def query_metrics(ranked: list[str], rels: dict[str, int], other: set[str] = frozenset()) -> dict:
    """trec_eval conventions: graded gains with a log2 discount, relevant = grade >= 1, strict = grade 2. A query
    with no relevant section gets None (excluded from means); judged@10 is the share of the top 10 that is judged.
    recall@20/50/100 and map@100 count only sections judged relevant: the pool is depth 10, so read them as bounds.
    xl_recall@10/50: recall over the relevant sections in `other`, the sections written in another language than the
    query (None when the query has none): the language gap, which the overall mean hides.
    p/f1@10 and @100: set precision and F1 of the top 10 and of the whole returned list (depth 100); p@100 divides
    by the number of sections returned when a filter leaves fewer than 100."""
    top = ranked[:CUT]
    rel = {s for s, g in rels.items() if g >= 1}
    xl = rel & other
    strict = {s for s, g in rels.items() if g >= 2}
    judged = sum(s in rels for s in top) / CUT
    if not rel:
        return {**{m: None for m in METRICS}, "judged@10": judged}
    dcg = sum(rels.get(s, 0) / math.log2(i + 2) for i, s in enumerate(top))
    ideal = sorted((g for g in rels.values() if g > 0), reverse=True)[:CUT]
    idcg = sum(g / math.log2(i + 2) for i, g in enumerate(ideal))
    return {"ndcg@10": dcg / idcg, "recall@10": len(rel & set(top)) / len(rel),
            "strict_recall@10": len(strict & set(top)) / len(strict) if strict else None,
            "mrr@10": next((1 / (i + 1) for i, s in enumerate(top) if s in rel), 0.0),
            "p@5": sum(s in rel for s in ranked[:5]) / 5, "judged@10": judged,
            **{f"recall@{n}": len(rel & set(ranked[:n])) / len(rel) for n in DEEP},
            **{f"xl_recall@{n}": len(xl & set(ranked[:n])) / len(xl) if xl else None for n in (10, 50)},
            **{f"{m}@{n}": v for n in (10, 100) for m, v in zip(("p", "f1"), prf(ranked[:n], rel))},
            "map@100": sum(hits / (i + 1) for hits, i in
                           zip(range(1, len(rel) + 1), (i for i, s in enumerate(ranked[:100]) if s in rel))) / len(rel)}


def prf(retrieved: list[str], rel: set[str]) -> tuple[float, float]:
    """Set precision and F1 of a retrieved list against the relevant set (0 when nothing is retrieved)."""
    hits = len(rel & set(retrieved))
    p, r = (hits / len(retrieved) if retrieved else 0.0), hits / len(rel)
    return p, (2 * p * r / (p + r) if hits else 0.0)


def strata(q: dict) -> dict[str, str]:
    lang = "en" if q["language"] == "en" else ("vi+" if benchmark.nodiac(q["text"]) != q["text"] else "vi-")
    return {"query_type": q["query_type"], "language": lang,
            "category": q.get("category_id") or q.get("hidden_facts", {}).get("category_id", "unknown")}


def aggregate(per_query: dict[str, dict], qs: list[dict]) -> dict:
    def mean(rows):
        out = {}
        for m in METRICS:
            vals = [r[m] for r in rows if r[m] is not None]
            out[m] = {"mean": round(float(np.mean(vals)), 4) if vals else None, "n": len(vals)}
        return out

    groups = {s: defaultdict(list) for s in STRATA}
    for q in qs:
        for s, value in strata(q).items():
            groups[s][value].append(per_query[q["query_id"]])
    return {"all": mean(list(per_query.values())),
            "by": {s: {k: mean(v) for k, v in sorted(g.items())} for s, g in groups.items()}}


# ---- statistics ----------------------------------------------------------------------------------------------------
def randomization(d: np.ndarray, n: int = 10000, seed: int = 0) -> float:
    """Two-sided paired randomization (sign-flip) test of mean(d) = 0."""
    d = np.asarray(d, dtype=float)
    if not d.any():
        return 1.0
    signs = np.random.default_rng(seed).choice([-1.0, 1.0], size=(n, len(d)))
    hits = np.sum(np.abs((signs * d).mean(axis=1)) >= abs(d.mean()) - 1e-12)
    return float((hits + 1) / (n + 1))


def bootstrap(d: np.ndarray, n: int = 10000, seed: int = 0, alpha: float = 0.05) -> tuple[float, float]:
    d = np.asarray(d, dtype=float)
    means = d[np.random.default_rng(seed).integers(0, len(d), size=(n, len(d)))].mean(axis=1)
    lo, hi = np.quantile(means, [alpha / 2, 1 - alpha / 2])
    return float(lo), float(hi)


def holm(ps: list[float]) -> list[float]:
    adj, running = [0.0] * len(ps), 0.0
    for rank, i in enumerate(np.argsort(ps, kind="stable")):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = running
    return adj


# ---- provenance ----------------------------------------------------------------------------------------------------
def git_info() -> dict:
    def git(*args):
        return subprocess.run(["git", *args], cwd=DATA.parent, capture_output=True, text=True, check=False).stdout.strip()

    try:
        # an uncommitted system file is dirty too: the run could not be reproduced from the commit
        dirty = git("status", "--porcelain", "--untracked-files=no") or git("ls-files", "--others", "--exclude-standard", "--", "eval/systems")
        return {"commit": git("rev-parse", "HEAD"), "dirty": bool(dirty)}
    except OSError:
        return {"commit": None, "dirty": None}


def environment(system: System) -> dict:
    libs = {}
    for p in ("bm25s", "numpy", "scikit-learn", "sentence-transformers", "transformers", "torch"):
        try:
            libs[p] = importlib.metadata.version(p)
        except importlib.metadata.PackageNotFoundError:
            pass
    torch = sys.modules.get("torch")
    return {"python": platform.python_version(), "platform": platform.platform(), "machine": platform.machine(),
            "cpu_count": os.cpu_count(), "torch_threads": torch.get_num_threads() if torch else None,
            "devices": sorted(system.devices), "libraries": libs}


def write_run(path: Path, tag: str, ranked: dict[str, list[tuple]]) -> None:
    lines = []
    for qid, hits in ranked.items():
        prev = math.inf
        for r, (sid, s) in enumerate(hits, 1):
            prev = round(min(s, prev - 1e-6), 6)  # strictly decreasing: trec_eval re-sorts by score
            lines.append(f"{qid} Q0 {sid} {r} {prev:.6f} {tag}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_summary(folder: Path) -> Path:
    rows = []
    for p in sorted(folder.glob("*.json")):
        r = json.loads(p.read_text(encoding="utf-8"))
        if "metrics" not in r or "latency_ms" not in r:  # generate/gate records share the folder: not runs
            continue
        rows.append({"tag": r["tag"], "split": r["split"], "variant": r["variant"] or "",
                     "index": r["index"]["version"],
                     **{m: r["metrics"]["all"].get(m, {}).get("mean") for m in METRICS},  # older files lack new metrics
                     "n": r["metrics"]["all"]["ndcg@10"]["n"], "latency_p50_ms": r["latency_ms"]["p50"],
                     "latency_p95_ms": r["latency_ms"]["p95"], "latency_mode": r["latency_ms"]["mode"],
                     "config_hash": r["config_hash"][:12], "commit": (r["git"]["commit"] or "")[:12]})
    path = folder / "summary.csv"
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["tag"])
        w.writeheader()
        w.writerows(rows)
    return path


# ---- commands ------------------------------------------------------------------------------------------------------
def evaluate(system_paths: list[Path], split: str = "dev", variant: str | None = None, experiment: str = "scratch",
             version: str | None = None, root: Path = benchmark.BENCH, results: Path = RESULTS,
             device_name: str = "auto", latency: bool = False, final: bool = False, index_path: Path | None = None,
             make_embedder=Embedder, make_reranker=Reranker, make_translator=Translator,
             make_restorer=Restorer) -> list[dict]:
    if split == "test" and not final:
        raise SystemExit("test is scored once, with frozen configurations (evaluation-plan.md 1): add --final")
    index = Index(index_path or (INDEXES / version if version else latest()))
    qs = benchmark.queries(split, root, variant)
    qrels_path = root / "qrels" / f"{split}.qrels"
    qrels = read_qrels(qrels_path)
    folder = results / experiment
    records = []
    for path in system_paths:
        cfg = load_system(path)
        tag = cfg["name"] + (f".{variant}" if variant else "")
        out = folder / f"{tag}.{split}.json"
        if split == "test" and out.exists():
            raise SystemExit(f"{out} exists: test results are not overwritten")
        make_system = System
        if cfg.get("crag"):  # A3: corrective retrieval around the same system (pipeline/crag.py)
            from .crag import CragSystem as make_system
        system = make_system(cfg, index, make_embedder, make_reranker, device_name, rerank_cache=not latency,
                             make_translator=make_translator, make_restorer=make_restorer)
        if latency:  # warm-up (model load, first-call overhead), then time every query with no cached scores
            for q in qs[:3]:
                system.run(q)
            for model in [m for _, m in system.stages] + [system.restorer]:
                if hasattr(model, "known"):
                    model.known.clear()
        hits0 = system.reranker.hits if system.reranker else 0
        ranked, times = {}, []
        for q in qs:
            t = time.perf_counter()
            ranked[q["query_id"]] = system.run(q)
            times.append((time.perf_counter() - t) * 1000)
        run_path = folder / "runs" / split / f"{tag}-{index.manifest['index_version']}.run"
        write_run(run_path, tag, ranked)
        per_query = {}
        for q in qs:  # sections in another language than the query, as worded in this split or variant
            rels = qrels.get(q["query_id"], {})
            other = {s for s in rels if index.sections[s]["language"] != q["language"]}
            per_query[q["query_id"]] = query_metrics([s for s, _ in ranked[q["query_id"]]], rels, other)
        record = {
            "tag": tag, "system": cfg["name"], "split": split, "variant": variant, "experiment": experiment,
            "config": cfg, "config_hash": sha(json.dumps(cfg, sort_keys=True, ensure_ascii=False)),
            "index": {"version": index.manifest["index_version"], "content_hash": index.manifest["content_hash"],
                      "chunks_hash": index.manifest["inputs"]["chunks"]},
            "models": system.models, "truncated_passages": system.truncated,
            "queries_sha256": sha(json.dumps([[q["query_id"], q["text"]] for q in qs], ensure_ascii=False)),
            "qrels_sha256": sha256_file(qrels_path) if qrels_path.exists() else None,
            "git": git_info(), "created_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
            "environment": environment(system),
            "latency_ms": {"p50": round(float(np.percentile(times, 50)), 1),
                           "p95": round(float(np.percentile(times, 95)), 1),
                           "mode": "measured" if latency else "cached",
                           "rerank_cache_hits": (system.reranker.hits - hits0) if system.reranker else None},
            "run_file": run_path.relative_to(folder).as_posix(), "rewrites": system.rewrites,
            "translations": system.translations,
            "crag": getattr(system, "crag", None),
            "metrics": aggregate(per_query, qs), "per_query": per_query,
        }
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        records.append(record)
        m = record["metrics"]["all"]
        scored = f"nDCG@10 {m['ndcg@10']['mean']} on {m['ndcg@10']['n']} queries" if m["ndcg@10"]["n"] \
            else f"no judged relevant sections yet (judged@10 {m['judged@10']['mean']})"
        print(f"{tag} [{split}{'/' + variant if variant else ''}, {record['index']['version']}]: {scored}; "
              f"latency p50 {record['latency_ms']['p50']} ms ({record['latency_ms']['mode']}) -> "
              f"{run_path.relative_to(results.parent)}")
    if records:
        write_summary(folder)
    return records


def compare(experiment: str, baseline: str, systems: list[str] | None = None, metric: str = "ndcg@10",
            split: str = "dev", variant: str | None = None, by: str | None = None, results: Path = RESULTS,
            root: Path = benchmark.BENCH, n: int = 10000, seed: int = 0, jira: str | None = None) -> Path:
    folder = results / experiment
    recs = {r["tag"]: r for r in (json.loads(p.read_text(encoding="utf-8")) for p in folder.glob(f"*.{split}.json"))}
    suffix = f".{variant}" if variant else ""
    base_tag = baseline + suffix
    if base_tag not in recs:
        raise SystemExit(f"no {split} result for {base_tag} in {folder}; have: {', '.join(sorted(recs))}")
    tags = [t + suffix for t in systems] if systems else \
        sorted(t for t, r in recs.items() if t != base_tag and r["variant"] == variant)
    base = recs[base_tag]
    for t in tags:
        if t not in recs:
            raise SystemExit(f"no {split} result for {t} in {folder}")
        r = recs[t]
        for key, what in (("qrels_sha256", "qrels"), ("queries_sha256", "queries")):
            if r[key] != base[key]:
                raise SystemExit(f"{t} and {base_tag} were scored on different {what}: rerun both with `pipeline eval`")
        if r["index"]["chunks_hash"] != base["index"]["chunks_hash"]:
            print(f"note: {t} runs on other chunks than {base_tag} (expected only when chunking is the variable)")
    rows = []
    for t in tags:
        pq = recs[t]["per_query"]
        common = sorted(q for q, v in base["per_query"].items() if v.get(metric) is not None
                        and pq.get(q, {}).get(metric) is not None)
        if len(common) < 2:
            raise SystemExit(f"{metric}: fewer than 2 judged queries in common; judge the pool first")
        a = np.array([base["per_query"][q][metric] for q in common])
        b = np.array([pq[q][metric] for q in common])
        d = b - a
        sd = float(d.std(ddof=1))
        rows.append({"tag": t, "mean": b.mean(), "delta": d.mean(), "ci": bootstrap(d, n, seed),
                     "p": randomization(d, n, seed), "wtl": (int((d > 1e-9).sum()), int((abs(d) <= 1e-9).sum()),
                                                           int((d < -1e-9).sum())),
                     "n": len(d), "sd": sd, "mde": MDE_Z * sd / math.sqrt(len(d)), "d": dict(zip(common, d))})
    for r, p in zip(rows, holm([r["p"] for r in rows])):
        r["p_holm"] = p
    mean_base = np.mean([v[metric] for v in base["per_query"].values() if v.get(metric) is not None])
    note = (f"Baseline mean {mean_base:.4f}. Paired randomization test ({n} sign flips, seed {seed}); Holm across "
            f"the {len(rows)} systems below; 95% bootstrap CI of the mean difference; MDE = smallest true difference "
            "found 80% of the time at alpha 0.05, from the spread of the differences.")
    lines = [f"# {experiment}: {metric} on {split}{'/' + variant if variant else ''}, baseline {base_tag}", "", note, "",
             "| System | Mean | Δ | 95% CI | p | p (Holm) | W/T/L | n | SD of Δ | MDE |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['tag']} | {r['mean']:.4f} | {r['delta']:+.4f} | [{r['ci'][0]:+.4f}, {r['ci'][1]:+.4f}] | "
                     f"{r['p']:.4f} | {r['p_holm']:.4f} | {'/'.join(map(str, r['wtl']))} | {r['n']} | {r['sd']:.4f} | "
                     f"{r['mde']:.4f} |")
    if by:
        groups = defaultdict(list)
        queries = {q["query_id"]: q for q in benchmark.queries(split, root, variant)}
        for qid in base["per_query"]:
            if qid in queries:
                groups[strata(queries[qid])[by]].append(qid)
        lines += ["", f"## Δ by {by} (descriptive, no test)", "", "| " + by + " | n | " +
                  " | ".join(r["tag"] for r in rows) + " |", "|---|---|" + "---|" * len(rows)]
        for g, qids in sorted(groups.items()):
            cells = []
            for r in rows:
                ds = [r["d"][q] for q in qids if q in r["d"]]
                cells.append(f"{np.mean(ds):+.4f} ({len(ds)})" if ds else "–")
            lines.append(f"| {g} | {len(qids)} | " + " | ".join(cells) + " |")
    path = folder / f"compare-{base_tag}-{metric}-{split}{'-by-' + by if by else ''}.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    if jira:  # whole table on the task, each system's row on the subtask that names it (pipeline/jira.py)
        from . import jira as jira_
        names = [r["tag"][: len(r["tag"]) - len(suffix)] for r in rows]
        print("posted to Jira:", ", ".join(jira_.post(jira, lines, dict(zip(names, lines[6:6 + len(rows)])), experiment)))
    return path


def cv(experiment: str, family: str, baseline: str, metric: str = "ndcg@10", folds: int = 5, split: str = "dev",
       results: Path = RESULTS, n: int = 10000, seed: int = 0) -> Path:
    """Choose one setting among the systems whose tag matches `family` (a glob) by k-fold cross-validation (R2): in
    each fold, the setting with the best mean on the other folds scores the held-out queries. Testing those held-out
    scores against the baseline gives an estimate that the choice itself does not inflate."""
    from collections import Counter
    from fnmatch import fnmatchcase

    folder = results / experiment
    recs = {r["tag"]: r for r in (json.loads(p.read_text(encoding="utf-8")) for p in folder.glob(f"*.{split}.json"))
            if r.get("variant") is None}  # query variants are scored on other queries
    tags = sorted(t for t in recs if fnmatchcase(t, family))
    if baseline not in recs or not tags:
        raise SystemExit(f"need {baseline} and systems matching {family!r} in {folder}")
    for t in tags:
        for key, what in (("qrels_sha256", "qrels"), ("queries_sha256", "queries")):
            if recs[t].get(key) != recs[baseline].get(key):
                raise SystemExit(f"{t} and {baseline} were scored on different {what}: rerun both with `pipeline eval`")
    pq = {t: recs[t]["per_query"] for t in {*tags, baseline}}
    qids = sorted(q for q in pq[baseline] if all(pq[t].get(q, {}).get(metric) is not None for t in pq))
    fold_of = {qids[i]: k % folds for k, i in enumerate(np.random.default_rng(seed).permutation(len(qids)))}

    def mean(t: str, qs: list[str]) -> float:
        return float(np.mean([pq[t][q][metric] for q in qs]))

    held, chosen = {}, []
    for f in range(folds):
        train = [q for q in qids if fold_of[q] != f]
        best = max(tags, key=lambda t: (round(mean(t, train), 12), t == baseline))  # a tie keeps the baseline
        chosen.append(best)
        held.update({q: pq[best][q][metric] for q in qids if fold_of[q] == f})
    d = np.array([held[q] - pq[baseline][q][metric] for q in qids])
    counts = Counter(chosen)
    pick = max(counts, key=lambda t: (counts[t], mean(t, qids)))
    lo, hi = bootstrap(d, n, seed)
    lines = [f"# {experiment}: {folds}-fold cross-validation of {family} on {split} {metric}, baseline {baseline}", "",
             (f"Folds: random split of the {len(qids)} queries (seed {seed}). Each fold uses the setting with the best "
              f"mean on the other {folds - 1} folds (a tie keeps the baseline). Held-out scores against the baseline: "
              f"paired randomization test ({n} sign flips), 95% bootstrap CI."), "",
             "| Fold | Queries | Chosen on the other folds | Held-out mean | Baseline on the fold |", "|---|---|---|---|---|"]
    for f, t in enumerate(chosen):
        qs = [q for q in qids if fold_of[q] == f]
        lines.append(f"| {f + 1} | {len(qs)} | {t} | {mean(t, qs):.4f} | {mean(baseline, qs):.4f} |")
    lines += ["", "| Cross-validated mean | Baseline mean | Δ | 95% CI | p | W/T/L | n |", "|---|---|---|---|---|---|---|",
              (f"| {mean(baseline, qids) + d.mean():.4f} | {mean(baseline, qids):.4f} | {d.mean():+.4f} | "
               f"[{lo:+.4f}, {hi:+.4f}] | {randomization(d, n, seed):.4f} | {int((d > 1e-9).sum())}/"
               f"{int((abs(d) <= 1e-9).sum())}/{int((d < -1e-9).sum())} | {len(d)} |"), "",
              (f"Setting chosen most often: {pick} ({counts[pick]} of {folds} folds; mean on all queries "
               f"{mean(pick, qids):.4f}, baseline {mean(baseline, qids):.4f}).")]
    path = folder / f"cv-{family.replace('*', '')}-{metric}-{split}.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return path
