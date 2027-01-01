"""CLI entrypoint for ``python -m physis_lab demo`` and ``physis-lab``."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Optional, Sequence

from .demos import run_all_fast_demos


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="physis-lab",
        description="PHYSIS non-invasive observatory, causal replay & fast (<10s) demos.",
    )
    parser.add_argument(
        "command",
        nargs="?",
        default="demo",
        choices=("demo", "self-check"),
        help="Run the fast reproducible PHYSIS observatory & intervention demos (default: demo).",
    )
    parser.parse_args(list(sys.argv[1:] if argv is None else argv))
    report = run_all_fast_demos()
    sys.stdout.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
