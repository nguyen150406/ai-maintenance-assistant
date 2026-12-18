"""AMA-39: build an immutable index version (data-knowledge-base.md B2).

registry + sections + cards + vocab  ->  data/indexes/<index_version>/
    manifest.json  chunks.jsonl  sections.jsonl  sources.jsonl  bm25/  embeddings.npy
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import shutil
from concurrent.futures import ThreadPoolExecutor
from importlib.metadata import PackageNotFoundError, version as pkg_version
from pathlib import Path

import numpy as np

from .lexical import BM25
from .chunk import chunk_section
from .common import (
    DATA, INDEXES, LIST_COLUMNS, load_config, load_sections, read_registry, sha256_file, sha256_text, split_list,
    write_jsonl,
)

CHUNK_META = ("source_type", "trust_level", "language", "category_ids", "brand_ids", "model_ids")


def analyzer_spec(lexical: dict) -> str:
    """The analyzer of a lexical config or manifest; builds before AMA-64 recorded it as `tokenizer: v1`."""
    return lexical.get("analyzer") or lexical.get("tokenizer") or "v1"


def _installed(package: str) -> str | None:
    try:
        return pkg_version(package)
    except PackageNotFoundError:
        return None


def _lang_text(value: dict | None) -> str:
    return " / ".join(v for k, v in sorted((value or {}).items(), key=lambda kv: kv[0] != "vi") if v)


def card_documents(root: Path) -> tuple[list[dict], list[tuple[dict, str]], list[dict]]:
    """Each card is a document of type curated_repair_card; each cause is one of its sections (B1)."""
    sources, sections, cards = [], [], []
    for path in sorted((root / "cards").glob("*.json")):
        card = json.loads(path.read_text(encoding="utf-8"))
        cards.append(card)
        cid, title = card["card_id"], _lang_text(card["title"])
        sources.append({"source_id": cid, "source_type": "curated_repair_card",
                        "trust_level": "high" if card["status"] == "reviewed" else "medium",
                        "title": title, "publisher": "AMA team", "url": f"data/cards/{path.name}", "language": "vi",
                        "category_ids": [card["category_id"]], "brand_ids": card["applies_to"]["brand_ids"],
                        "model_ids": card["applies_to"]["model_ids"], "licence": "project",
                        "version": str(card["version"]), "status": card["status"]})
        for n, cause in enumerate(card["causes"], 1):
            lines = []  # the card title and cause title are the heading path, which every chunk already starts with
            if cause.get("confirm_by"):
                lines.append("Dấu hiệu: " + _lang_text(cause["confirm_by"]))
            for step in cause["steps"]:
                who = "Cần thợ kỹ thuật: " if step["actor"] == "technician" else ""
                lines.append(f"Bước {step['order']}: {who}{_lang_text(step['instruction'])}")
            text = "\n".join(lines)
            sections.append(({"section_id": cause["section_id"], "document_id": cid, "order": n,
                              "heading_path": [title, _lang_text(cause["title"])], "section_type": "troubleshooting",
                              "language": "vi", "char_count": len(text), "text_sha256": sha256_text(text)}, text))
    return sources, sections, cards


def collect_inputs(root: Path) -> tuple[dict, list[tuple[dict, str]], list[dict]]:
    _, rows = read_registry(root / "registry" / "sources.csv")
    sources = {}
    for r in rows:
        if r["status"] == "ingested":
            rec = {k: v for k, v in r.items() if k not in ("excluded_reason", "notes")}
            rec.update({c: split_list(r[c]) for c in LIST_COLUMNS})
            sources[r["source_id"]] = rec
    sections = [(m, t) for m, t in load_sections(root) if m["document_id"] in sources]
    missing = [m["section_id"] for m, t in sections if t is None]
    if missing:
        raise SystemExit(f"{len(missing)} sections have no text here (first: {missing[0]}); run `pipeline extract`")
    card_sources, card_sections, cards = card_documents(root)
    sources.update({s["source_id"]: s for s in card_sources})
    return sources, sections + card_sections, cards


def default_encoder(dense: dict):
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(dense["model"], revision=dense.get("revision"), device="cpu")
    revision = dense.get("revision")
    if not revision:  # record the commit that was actually loaded from the Hugging Face cache
        from huggingface_hub import snapshot_download

        revision = Path(snapshot_download(dense["model"], local_files_only=True)).name

    def encode(texts: list[str]) -> np.ndarray:
        return model.encode([dense["passage_prefix"] + t for t in texts], batch_size=dense.get("batch_size", 32),
                            normalize_embeddings=True, convert_to_numpy=True).astype(np.float32)

    return encode, revision


CONTEXT_PROMPT = """<document>
{document}
</document>
Here is a chunk of that document:
<chunk>
{chunk}
</chunk>
Write one short sentence, in the chunk's language, that situates this chunk within the document (device, brand, problem) to improve search retrieval of the chunk. Answer with the sentence only."""


def add_context(chunks: list[dict], sections: list[tuple[dict, str]], cx: dict, llm=None) -> None:
    """Anthropic's contextual retrieval: the sentence goes before the chunk text (heading path and all), for BM25, the
    embedder and the rerankers alike. Calls are cached, so a rebuild costs nothing. The document is cut at
    cx["doc_chars"] characters."""
    from .llm import LLM

    llm = llm or LLM(cx["model"], effort=cx.get("effort", "low"), thinking=cx.get("thinking"))
    docs: dict[str, list[str]] = {}
    for meta, text in sections:
        docs.setdefault(meta["document_id"], []).append(" > ".join(meta["heading_path"]) + "\n" + text)
    def ask(c):
        doc = "\n\n".join(docs[c["document_id"]])[: cx.get("doc_chars", 8000)]
        return llm.chat([{"role": "user", "content": CONTEXT_PROMPT.format(document=doc, chunk=c["text"])}],
                        max_tokens=cx.get("max_tokens", 1024))["content"]

    with ThreadPoolExecutor(cx.get("workers", 8)) as pool:  # network-bound: parallel calls
        sentences = list(pool.map(ask, chunks))
    for c, s in zip(chunks, sentences):
        if s := " ".join(s.split()):
            c["text"] = f"{s}\n{c['text']}"


def build(config: dict, root: Path = DATA, out: Path = INDEXES, version: str | None = None, encoder=None) -> Path:
    sources, sections, cards = collect_inputs(root)
    ch = config["chunking"]
    params = {k: v for k, v in ch.items() if k != "strategy"}
    names = {}  # C2 meta prefix: device names in both languages and brand names
    if params.get("prefix") == "meta":
        for kind, key in (("categories", "category_id"), ("brands", "brand_id")):
            for line in (root / "vocab" / f"{kind}.jsonl").read_text(encoding="utf-8").splitlines():
                v = json.loads(line)
                names[v[key]] = " / ".join(v["name"].values()) if isinstance(v["name"], dict) else v["name"]
    chunks = []
    for meta, text in sections:
        src = sources[meta["document_id"]]
        tags = " · ".join(names[i] for i in src.get("category_ids", []) + src.get("brand_ids", []) if i in names)
        for c in chunk_section(meta, text, ch["strategy"], tags=tags, **params):
            c.update({k: src[k] for k in CHUNK_META if k in src}, document_id=meta["document_id"], language=meta["language"],
                     heading_path=meta["heading_path"], section_type=meta["section_type"])
            c.update({k: meta[k] for k in ("page_start", "page_end") if k in meta})
            chunks.append(c)

    if cx := params.get("context"):  # C2 contextual chunks: an LLM sentence that places the chunk in its document
        add_context(chunks, sections, cx)
    lines = "".join(json.dumps(c, ensure_ascii=False, sort_keys=True) + "\n" for c in chunks)
    inputs = {"registry": sha256_file(root / "registry" / "sources.csv"),
              "vocab": sha256_text("".join(sha256_file(p) for p in sorted((root / "vocab").glob("*.jsonl")))),
              "chunks": sha256_text(lines)}
    config_hash = sha256_text(json.dumps(config, sort_keys=True))
    content_hash = hashlib.sha256((config_hash + json.dumps(inputs, sort_keys=True)).encode()).hexdigest()
    version = version or f"kb-{dt.date.today().isoformat()}-{content_hash[:6]}"
    final = out / version
    if final.exists():
        old = json.loads((final / "manifest.json").read_text(encoding="utf-8"))
        if old["content_hash"] != content_hash:
            raise SystemExit(f"{version} already exists with different content; index versions are immutable")
        print(f"{version} already built from the same inputs; nothing to do")
        return final

    tmp = out / f".{version}.tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    (tmp / "chunks.jsonl").write_text(lines, encoding="utf-8")
    write_jsonl(tmp / "sections.jsonl", [{**m, "text": t} for m, t in sections])
    write_jsonl(tmp / "sources.jsonl", list(sources.values()))
    write_jsonl(tmp / "cards.jsonl", cards)
    shutil.copytree(root / "vocab", tmp / "vocab")  # the version is self-contained: load-db needs nothing else

    lex = config.get("lexical", {})
    bm25 = BM25(chunks, analyzer_spec(lex), lex.get("k1", 1.5), lex.get("b", 0.75))
    bm25.model.save(str(tmp / "bm25"), show_progress=False)

    dense = config.get("dense", {})
    model = dim = revision = None
    if dense.get("enabled"):
        encode, revision = encoder or default_encoder(dense)
        vectors = encode([c["text"] for c in chunks])
        np.save(tmp / "embeddings.npy", vectors)
        model, dim = dense["model"], int(vectors.shape[1])

    manifest = {
        "index_version": version, "created_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "content_hash": content_hash, "config_hash": config_hash, "config": config, "inputs": inputs,
        "counts": {"sources": len(sources), "sections": len(sections), "chunks": len(chunks), "cards": len(cards),
                   "vocabulary": len(bm25.vocab)},
        "chunking_strategy": ch["strategy"], "analyzer": analyzer_spec(lex),
        "embedding": {"model": model, "revision": revision, "dim": dim, "normalized": True} if model else None,
        "libraries": {p: _installed(p) for p in ("bm25s", "numpy", "sentence-transformers")},
    }
    (tmp / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.rename(final)  # a failed build leaves only the hidden .tmp folder, never a half version
    return final


def run(config_path, version: str | None = None) -> int:
    path = build(load_config(config_path), version=version)
    m = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    emb = m["embedding"]
    print(f"{m['index_version']}: {m['counts']['sources']} sources, {m['counts']['sections']} sections, "
          f"{m['counts']['chunks']} chunks ({m['chunking_strategy']}), BM25 vocabulary {m['counts']['vocabulary']}, "
          f"embeddings {emb['model'] + ' ' + str(emb['dim']) + 'd' if emb else 'disabled'} -> {path}")
    return 0
