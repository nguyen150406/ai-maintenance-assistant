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
    return 2


if __name__ == "__main__":
    sys.exit(main())
