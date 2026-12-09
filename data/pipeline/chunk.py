"""AMA-35: split sections into chunks. One strategy per build, chosen in configs/kb.yaml.

Chunks never cross a section (data-knowledge-base.md D2). Chunk ID: <section_id>@<strategy>-NNN.
The indexed text starts with the heading path, so a short chunk (one table row) keeps its context.
"""
from __future__ import annotations

import re


def section_parts(text: str, **_) -> list[str]:
    return [text]


def fixed_parts(text: str, max_words: int = 200, overlap_words: int = 40, **_) -> list[str]:
    """Naive word windows: ignores lines and tables, so it can cut a table row in half (the RQ4 baseline)."""
    words = text.split()
    step = max_words - overlap_words
    return [" ".join(words[i:i + max_words]) for i in range(0, max(len(words) - overlap_words, 1), step)]


def table_rows_parts(text: str, max_chars: int = 1200, **_) -> list[str]:
    """Each table row is its own part, after the table's first (header) row; other lines grouped up to max_chars.

    A line longer than max_chars is split after sentence ends. A lead-in line ending in ":" moves to the part it
    introduces, and is dropped before a table (each row already carries the header) or at the end of the section.
    """
    lines = [p for line in text.splitlines() for p in split_long(line, max_chars)]
    out, buf = [], []

    def flush():
        if buf and buf[-1].endswith(":"):
            buf.pop()
        if buf:
            out.append("\n".join(buf))
        buf.clear()

    i = 0
    while i < len(lines):
        if lines[i].startswith("|"):
            j = i
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            flush()
            rows = lines[i:j]
            out.extend([rows[0]] if len(rows) == 1 else [rows[0] + "\n" + r for r in rows[1:]])
            i = j
        else:
            if buf and sum(len(b) + 1 for b in buf) + len(lines[i]) > max_chars:
                carry = [buf.pop()] if buf[-1].endswith(":") else []
                flush()
                buf.extend(carry)
            buf.append(lines[i])
            i += 1
    flush()
    return out


def split_long(line: str, max_chars: int) -> list[str]:
    """Split a text line longer than max_chars after sentence ends; a single longer sentence stays whole."""
    if len(line) <= max_chars or line.startswith("|"):
        return [line]
    out, cur = [], ""
    for sentence in re.split(r"(?<=[.!?…])\s+", line):
        if cur and len(cur) + 1 + len(sentence) > max_chars:
            out.append(cur)
            cur = sentence
        else:
            cur = f"{cur} {sentence}".strip()
    return out + [cur]


STRATEGIES = {"section": section_parts, "fixed": fixed_parts, "table_rows": table_rows_parts}


def chunk_section(meta: dict, text: str, strategy: str, **params) -> list[dict]:
    if strategy not in STRATEGIES:
        raise ValueError(f"unknown chunking strategy {strategy!r}; use one of {sorted(STRATEGIES)}")
    context = " > ".join(meta["heading_path"])
    parts = [p for p in STRATEGIES[strategy](text, **params) if p.strip()]
    return [{"chunk_id": f"{meta['section_id']}@{strategy}-{n:03d}", "section_id": meta["section_id"],
             "strategy": strategy, "order": n, "text": f"{context}\n{p}"} for n, p in enumerate(parts, 1)]


def run(config_path) -> int:
    """Compare strategies on the extracted corpus (counts only; retrieval quality is measured in M07.3)."""
    from .common import load_config, load_sections

    params = {k: v for k, v in load_config(config_path)["chunking"].items() if k != "strategy"}
    sections = [(m, t) for m, t in load_sections() if t]
    if not sections:
        print("no extracted section text; run `pipeline extract` first")
        return 1
    rows = [line for _, t in sections for line in t.splitlines() if line.startswith("|")]
    print(f"{len(sections)} sections, {len(rows)} table rows")
    print(f"{'strategy':<12}{'chunks':>8}{'mean chars':>12}{'max chars':>11}{'table rows cut':>16}")
    for name in STRATEGIES:
        chunks = [c for m, t in sections for c in chunk_section(m, t, name, **params)]
        sizes = [len(c["text"]) for c in chunks]
        joined = [c["text"] for c in chunks]
        cut = sum(1 for r in rows if not any(r in c for c in joined))
        print(f"{name:<12}{len(chunks):>8}{sum(sizes) / len(sizes):>12.0f}{max(sizes):>11}{cut:>16}")
    return 0
