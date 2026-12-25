"""The command line."""

import argparse
import sys
from pathlib import Path

import report


def main() -> int:
    parser = argparse.ArgumentParser(prog="report")
    parser.add_argument("--version", action="version", version=report.__version__)
    parser.add_argument("format", help=f"one of: {', '.join(sorted(report.FORMATS))}")
    parser.add_argument("file", type=Path)
    options = parser.parse_args()
    try:
        print(report.render(options.format, report.read(options.file)))
    except ValueError as error:
        print(f"report: {error}", file=sys.stderr)
        return 2
    return 0
