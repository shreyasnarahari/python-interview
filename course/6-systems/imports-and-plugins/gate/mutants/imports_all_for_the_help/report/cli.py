"""The command line."""

import argparse
import sys
from pathlib import Path

import report
from report.formats import NAMES, load


def check() -> int:
    """Import every format, and say what is wrong with those that cannot be imported."""
    broken = 0
    for name in NAMES:
        try:
            load(name)
        except Exception as error:
            print(f"{name}: {type(error).__name__}: {error}")
            broken += 1
    return 1 if broken else 0


def check_quietly() -> None:
    for name in NAMES:
        try:
            load(name)
        except ImportError:
            pass


def main() -> int:
    check_quietly()
    parser = argparse.ArgumentParser(prog="report")
    parser.add_argument("--version", action="version", version=report.__version__)
    parser.add_argument("--check", action="store_true", help="import all formats, and do no more")
    parser.add_argument("format", nargs="?", help=f"one of: {', '.join(NAMES)}")
    parser.add_argument("file", nargs="?", type=Path)
    options = parser.parse_args()
    if options.check:
        return check()
    if options.format is None or options.file is None:
        parser.error("a format and a file are required")
    try:
        if options.format not in report.FORMATS:
            raise ValueError(f"unknown format {options.format!r}")
        rows = report.read(options.file)
    except ValueError as error:
        print(f"report: {error}", file=sys.stderr)
        return 2
    # Not inside "try": a ValueError from here on is a bug of ours, not a mistake of the user.
    print(report.render(options.format, rows))
    return 0
