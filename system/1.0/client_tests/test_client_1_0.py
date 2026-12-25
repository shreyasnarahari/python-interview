"""What a client of streamforge 1.0 relies on. This file never changes again."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

import streamforge
from streamforge import Event, EventError, Level, Summary, read_events, summarize

LINES = [
    '{"level": "info", "message": "start", "host": "a"}\n',
    "\n",
    '{"level": "ERROR", "message": "disk full"}\n',
]
REPORT = "total=2\nDEBUG=0\nINFO=1\nWARNING=0\nERROR=1\nCRITICAL=0"


def test_reads_text_and_bytes() -> None:
    expected = [Event(Level.INFO, "start"), Event(Level.ERROR, "disk full")]
    assert list(read_events(LINES)) == expected
    assert list(read_events(line.encode() for line in LINES)) == expected
    assert expected[0].level == "INFO" and expected[0].message == "start"


def test_counts() -> None:
    summary = summarize(read_events(LINES))
    assert isinstance(summary, Summary)
    assert (summary.total, summary.counts[Level.ERROR], summary.counts[Level.DEBUG]) == (2, 1, 0)
    assert list(summary.counts) == ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
    assert str(summary) == REPORT


def test_skips_wrong_lines() -> None:
    found: list[Event | None] = []
    for line in [*LINES, "broken"]:
        try:
            found += read_events([line])
        except ValueError:
            found.append(None)
    assert len(found) == 3 and found[-1] is None


def test_error_has_the_line_number() -> None:
    with pytest.raises(EventError) as caught:
        list(read_events([*LINES, "broken"]))
    assert caught.value.line_number == 4
    assert isinstance(caught.value.__cause__, json.JSONDecodeError)


def test_parses_one_line() -> None:
    assert streamforge.parse_event(LINES[0]) == Event(Level.INFO, "start")
    with pytest.raises(EventError, match="7"):
        streamforge.parse_event("[]", line_number=7)


def test_uses_the_command(tmp_path: Path) -> None:
    source, report = tmp_path / "events.jsonl", tmp_path / "report.txt"
    source.write_text("".join(LINES), encoding="utf-8")
    command = [sys.executable, "-m", "streamforge", "summary", str(source)]
    shown = subprocess.run(command, capture_output=True, text=True, check=True)
    assert shown.stdout == f"{REPORT}\n"
    subprocess.run([*command, "--output", str(report)], check=True)
    assert report.read_text(encoding="utf-8") == f"{REPORT}\n"
    version = subprocess.run(
        [*command[:3], "--version"], capture_output=True, text=True, check=True
    )
    assert version.stdout == f"streamforge {streamforge.__version__}\n"
    source.write_text("broken", encoding="utf-8")
    assert subprocess.run(command, capture_output=True, check=False).returncode == 1
