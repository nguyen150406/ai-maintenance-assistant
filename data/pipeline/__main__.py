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
    args = p.parse_args()

    if args.cmd == "collect":
        from . import collect
        return 1 if collect.run(args.only, args.force) else 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
