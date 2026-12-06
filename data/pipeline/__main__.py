"""CLI: uv run python -m pipeline <command> (run from data/)."""
from __future__ import annotations

import argparse
import sys


def main() -> int:
    p = argparse.ArgumentParser(prog="pipeline")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect", help="download registered sources into data/raw (AMA-23)")
    c.add_argument("--only", nargs="*", help="source_ids to collect")
    c.add_argument("--force", action="store_true", help="download again even if already collected")
    e = sub.add_parser("extract", help="extract stable sections from raw files (AMA-25)")
    e.add_argument("--only", nargs="*", help="source_ids to extract")
    k = sub.add_parser("chunk", help="compare chunking strategies on the extracted corpus (AMA-35)")
    k.add_argument("--config", default="configs/kb.yaml")
    b = sub.add_parser("build", help="build an immutable index version: chunks, BM25, embeddings (AMA-39)")
    b.add_argument("--config", default="configs/kb.yaml")
    b.add_argument("--version", help="index version name (default kb-<date>-<hash6>)")
    s = sub.add_parser("search", help="query an index version, print sections with provenance (AMA-39)")
    s.add_argument("query")
    s.add_argument("--version", help="index version (default: latest build)")
    s.add_argument("--mode", choices=["bm25", "dense"], default="bm25")
    s.add_argument("-k", type=int, default=5)
    s.add_argument("--category")
    s.add_argument("--brand")
    s.add_argument("--model")
    d = sub.add_parser("load-db", help="load an index version into the PostgreSQL kb schema (DATABASE_URL)")
    d.add_argument("--version", help="index version (default: latest build)")
    v = sub.add_parser("validate", help="integrity and compatibility checks of the KB (AMA-40)")
    v.add_argument("--version", help="index version to check (default: latest build, if any)")
    v.add_argument("--freeze-benchmark", action="store_true", help="record checksums of benchmark test splits (AMA-34)")
    args = p.parse_args()

    if args.cmd == "collect":
        from . import collect
        return 1 if collect.run(args.only, args.force) else 0
    if args.cmd == "extract":
        from . import extract
        return 1 if extract.run(args.only) else 0
    if args.cmd == "chunk":
        from . import chunk
        return chunk.run(args.config)
    if args.cmd == "build":
        from . import build
        return build.run(args.config, args.version)
    if args.cmd == "search":
        from . import search
        return search.run(args.query, args.version, args.mode, args.k, args.category, args.brand, args.model)
    if args.cmd == "load-db":
        from . import db
        return db.run(args.version)
    if args.cmd == "validate":
        from . import validate_kb
        return validate_kb.run(args.version, freeze=args.freeze_benchmark)
    return 2


if __name__ == "__main__":
    sys.exit(main())
