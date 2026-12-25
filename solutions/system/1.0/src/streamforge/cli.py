"""The command line."""

import argparse
import os
import sys
import tempfile
from pathlib import Path

import streamforge
from streamforge.events import EventError, read_events
from streamforge.summary import summarize


def replace_file(path: Path, text: str) -> None:
    """Write next to the target, then rename. So there is always a complete file."""
    handle, name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            file.write(text)
        os.replace(name, path)
    except BaseException:
        os.unlink(name)
        raise


def summary(source: Path, output: Path | None) -> int:
    try:
        with source.open("rb") as lines:
            report = f"{summarize(read_events(lines))}\n"
        if output is None:
            sys.stdout.write(report)
        else:
            replace_file(output, report)
    except EventError as error:
        print(f"streamforge: {source}: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        name = error.filename or source
        print(f"streamforge: {name}: {error.strerror}", file=sys.stderr)
        return 1
    return 0


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="streamforge", description=streamforge.__doc__)
    parser.add_argument(
        "--version", action="version", version=f"streamforge {streamforge.__version__}"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("summary", help="count the events in a file by level")
    command.add_argument("file", type=Path)
    command.add_argument("--output", type=Path, help="write the report into this file")
    options = parser.parse_args(arguments)
    return summary(options.file, options.output)
