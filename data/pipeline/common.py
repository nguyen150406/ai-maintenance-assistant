"""Paths and small I/O helpers shared by the pipeline steps."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent
REGISTRY = DATA / "registry" / "sources.csv"
RAW = DATA / "raw"                       # git-ignored: downloaded originals
SECTIONS_META = DATA / "sections"        # committed: section metadata (no copyrighted text)
PROCESSED = DATA / "processed"           # git-ignored: section text, reports
INDEXES = DATA / "indexes"               # git-ignored: built indexes per index_version
LIST_COLUMNS = ("brand_ids", "category_ids", "model_ids")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def slug(source_id: str) -> str:
    return source_id.split(":", 1)[1]


def read_registry(path: Path = REGISTRY) -> tuple[list[str], list[dict]]:
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return list(reader.fieldnames or []), list(reader)


def write_registry(columns: list[str], rows: list[dict], path: Path = REGISTRY) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def split_list(value: str) -> list[str]:
    return [v.strip() for v in (value or "").split(";") if v.strip()]


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def raw_file(source_id: str) -> Path | None:
    """The downloaded or manually saved original of a source, whatever its extension."""
    hits = sorted(RAW.glob(slug(source_id) + ".*"))
    return hits[0] if hits else None


def load_config(path: Path) -> dict:
    import yaml

    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def load_sections(root: Path = DATA) -> list[tuple[dict, str | None]]:
    """(metadata, text) of every extracted section, in file and section order. Text is None if not extracted here."""
    out = []
    for path in sorted((root / "sections").glob("*.jsonl")):
        texts = {r["section_id"]: r["text"] for r in read_jsonl(root / "processed" / "sections" / path.name)}
        out.extend((m, texts.get(m["section_id"])) for m in read_jsonl(path))
    return out
