"""Command line entry point for the jsondiff tool."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from jsondiff.diff import Change, diff_values

EXIT_SAME = 0
EXIT_DIFFERENT = 1
EXIT_ERROR = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jsondiff",
        description="Compare two JSON documents by structure.",
    )
    parser.add_argument("left", type=Path, help="baseline document")
    parser.add_argument("right", type=Path, help="candidate document")
    parser.add_argument(
        "--ignore-keys",
        default="",
        metavar="LIST",
        help="comma separated object keys to skip at any depth",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="emit changes as a JSON array",
    )
    parser.add_argument("--quiet", action="store_true", help="keep the exit code, drop the output")
    return parser


def parse_ignore(raw: str) -> frozenset[str]:
    return frozenset(part.strip() for part in raw.split(",") if part.strip())


def load(path: Path) -> object:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def format_text(changes: list[Change]) -> str:
    return "\n".join(change.render() for change in changes)


def format_json(changes: list[Change]) -> str:
    return json.dumps([change.as_dict() for change in changes], indent=2, sort_keys=True)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        left = load(args.left)
        right = load(args.right)
    except OSError as exc:
        print(f"jsondiff: {exc}", file=sys.stderr)
        return EXIT_ERROR
    except json.JSONDecodeError as exc:
        print(f"jsondiff: invalid json: {exc}", file=sys.stderr)
        return EXIT_ERROR
    changes = diff_values(left, right, ignore=parse_ignore(args.ignore_keys))
    if not args.quiet and changes:
        print(format_json(changes) if args.as_json else format_text(changes))
    return EXIT_DIFFERENT if changes else EXIT_SAME


if __name__ == "__main__":
    raise SystemExit(main())
