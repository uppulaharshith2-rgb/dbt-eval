"""CLI entrypoint: `dbt-eval run <target>`."""

from __future__ import annotations

import argparse
import sys
from typing import Sequence

from . import __version__
from .loader import LoaderError
from .report import render_json, render_text
from .runner import run_target


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dbt-eval",
        description="dbt test syntax for LLM outputs.",
    )
    parser.add_argument(
        "--version", action="version", version=f"dbt-eval {__version__}"
    )
    sub = parser.add_subparsers(dest="command")

    run_p = sub.add_parser("run", help="Run eval suites under a target path.")
    run_p.add_argument(
        "target",
        help="Path to a suite (.yml) or a directory containing evals/*.yml",
    )
    run_p.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
        help="Output format (default: text).",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command != "run":
        parser.print_help(sys.stderr)
        return 2

    try:
        suites = run_target(args.target)
    except LoaderError as e:
        print(f"dbt-eval: {e}", file=sys.stderr)
        return 2

    if args.format == "json":
        sys.stdout.write(render_json(suites) + "\n")
    else:
        sys.stdout.write(render_text(suites))

    return 0 if all(s.passed for s in suites) else 1


if __name__ == "__main__":
    raise SystemExit(main())
