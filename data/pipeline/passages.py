"""G2 (AMA-140, AMA-141): how the context of an answer is built from the top k sections of a run.

context: full = the section text (the G1 context); chunks = the matched chunk of each section; chunks+neighbours =
that chunk and the chunks before and after it in the same section. Runs keep section ids only, so the matched chunk
is recomputed here: the best BM25 chunk of the section for the query (the index's default analyzer).
order: best = rank order of the run; document = grouped by source document, then by position in it.
"""
from __future__ import annotations

from types import SimpleNamespace

CONTEXTS = {"full": None, "chunks": 0, "chunks+neighbours": 1}  # radius of the neighbour window
ORDERS = ("best", "document")


def window(n: int, hit: int, radius: int) -> list[int]:
    """Positions kept of a section's n chunks: the matched one and `radius` neighbours, clipped at the section edges."""
    return list(range(max(0, hit - radius), min(n, hit + radius + 1)))


def document_order(index, sids: list[str]) -> list[str]:
    """Grouped by source document (documents in the order of their best section), then by position in the document."""
    first: dict[str, int] = {}
    for n, sid in enumerate(sids):
        first.setdefault(index.sections[sid]["document_id"], n)
    return sorted(sids, key=lambda s: (first[index.sections[s]["document_id"]], index.sections[s]["order"]))


def body(chunk: dict) -> str:
    # ponytail: strips the default `heading` prefix only; a C2 `meta` index would keep its tag line
    return chunk["text"].removeprefix(" > ".join(chunk["heading_path"]) + "\n")


def select(index, sids: list[str], query: str, mode: str = "full", order: str = "best"):
    """(sids in the asked order, the index as generate.context reads it). For the chunk modes the text of each section
    is its kept chunks only, and `kept` = (positions kept, chunks in the section)."""
    if order == "document":
        sids = document_order(index, sids)
    if CONTEXTS[mode] is None:
        return sids, index
    scores, sections = index.scores(query, "bm25"), {}
    for sid in sids:
        ids = [i for i, c in enumerate(index.chunks) if c["section_id"] == sid]  # build.py writes them in order
        keep = window(len(ids), max(range(len(ids)), key=lambda j: scores[ids[j]]), CONTEXTS[mode])
        sections[sid] = {**index.sections[sid], "text": "\n".join(body(index.chunks[ids[j]]) for j in keep),
                         "kept": (keep, len(ids))}
    return sids, SimpleNamespace(sections=sections, sources=index.sources)
