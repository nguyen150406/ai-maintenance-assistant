"""AMA-35: split sections into chunks. One strategy per build, chosen in configs/kb.yaml.

Chunks never cross a section (data-knowledge-base.md D2). Chunk ID: <section_id>@<strategy>-NNN.
The indexed text starts with the heading path, so a short chunk (one table row) keeps its context.
"""
from __future__ import annotations

import itertools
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
    out = []
    for is_table, run in itertools.groupby(lines, key=lambda line: line.startswith("|")):
        run = list(run)
        if is_table:
            out.extend([run[0]] if len(run) == 1 else [run[0] + "\n" + r for r in run[1:]])
        else:
            if run[-1].endswith(":"):
                run.pop()
            out.extend(pack(run, max_chars))
    return out


def pack(lines: list[str], max_chars: int) -> list[str]:
    """Group lines into as few parts as fit in max_chars, of about equal size, so there is no tiny last part.

    The smallest capacity that still gives the greedy part count is found by binary search (linear partition).
    """
    if not lines:
        return []
    n = len(greedy(lines, max_chars))
    lo, hi = max(map(len, lines)), max_chars
    while lo < hi:
        mid = (lo + hi) // 2
        if len(greedy(lines, mid)) <= n:
            hi = mid
        else:
            lo = mid + 1
    return ["\n".join(part) for part in greedy(lines, hi)]


def greedy(lines: list[str], cap: int) -> list[list[str]]:
    """Fill each part up to cap characters; a lead-in line ending in ":" moves on with the line it introduces."""
    parts, buf, size = [], [], 0
    for line in lines:
        if buf and size + len(line) > cap:
            carry = [buf.pop()] if buf[-1].endswith(":") else []
            if buf:
                parts.append(buf)
            buf, size = carry, sum(len(c) + 1 for c in carry)
        buf.append(line)
        size += len(line) + 1
    return parts + [buf]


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


def chunk_section(meta: dict, text: str, strategy: str, prefix: str = "heading", tags: str = "",
                  **params) -> list[dict]:
    """prefix (C2): heading = the heading path before every chunk; none = the bare text; meta = a line of device and
    brand names (`tags`, both languages) before the heading path."""
    if strategy not in STRATEGIES:
        raise ValueError(f"unknown chunking strategy {strategy!r}; use one of {sorted(STRATEGIES)}")
    if prefix not in ("heading", "none", "meta"):
        raise ValueError(f"unknown chunk prefix {prefix!r}; use heading, none or meta")
    context = {"heading": " > ".join(meta["heading_path"]) + "\n", "none": "",
               "meta": (f"{tags}\n" if tags else "") + " > ".join(meta["heading_path"]) + "\n"}[prefix]
    parts = [p for p in STRATEGIES[strategy](text, **params) if p.strip()]
    return [{"chunk_id": f"{meta['section_id']}@{strategy}-{n:03d}", "section_id": meta["section_id"],
             "strategy": strategy, "order": n, "text": f"{context}{p}"} for n, p in enumerate(parts, 1)]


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
