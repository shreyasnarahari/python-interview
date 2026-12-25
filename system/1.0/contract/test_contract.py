import json
import re
import tracemalloc
from collections.abc import Iterator
from importlib.util import find_spec
from pathlib import Path
from types import ModuleType

import pytest

from tests.packages import Installed
from tests.releases import failures, project, source_errors, suite, type_report

needs_mypy = pytest.mark.skipif(find_spec("mypy") is None, reason="mypy is not installed")
BAD_LINES = {
    "invalid JSON": "secret",
    "not an object": '["secret"]',
    "no level": '{"message": "secret"}',
    "no message": '{"level": "INFO", "note": "secret"}',
    "level is not a string": '{"level": 3, "message": "secret"}',
    "message is not a string": '{"level": "INFO", "message": ["secret"]}',
    "unknown level": '{"level": "secret", "message": "hello"}',
}


def line(level: str, message: str = "hello") -> str:
    return json.dumps({"level": level, "message": message}) + "\n"


def test_the_package(package: Installed, subject_path: Path) -> None:
    assert (package.metadata["Name"], package.metadata["Version"]) == ("streamforge", "1.0.0")
    assert package.metadata["Requires-Python"] == ">=3.12"
    assert package.metadata.get_all("Requires-Dist") is None
    assert "streamforge/py.typed" in package.files, "type checkers ignore the annotations"
    folder = project(subject_path)
    changes = (folder / "CHANGELOG.md").read_text(encoding="utf-8")
    assert re.search(r"^## 1\.0\.0", changes, re.MULTILINE)


def test_public_names(library: ModuleType) -> None:
    names = {"Event", "EventError", "Level", "Summary", "parse_event", "read_events", "summarize"}
    assert set(library.__all__) == names | {"__version__"}
    assert library.__version__ == "1.0.0"
    assert [str(level) for level in library.Level] == [
        "DEBUG",
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL",
    ]
    event = library.Event(library.Level.INFO, "hello")
    assert event == library.Event(level=library.Level.INFO, message="hello")
    with pytest.raises(AttributeError):
        event.message = "changed"


def test_parses_an_event(library: ModuleType) -> None:
    event = library.parse_event('{"level": "info", "message": "hello", "host": 5}\n', 4)
    assert event == library.Event(library.Level.INFO, "hello")
    assert isinstance(event.level, library.Level)


@pytest.mark.parametrize("bad", BAD_LINES.values(), ids=BAD_LINES.keys())
def test_a_bad_line(library: ModuleType, bad: str) -> None:
    with pytest.raises(library.EventError) as captured:
        library.parse_event(bad, 731)
    assert issubclass(library.EventError, ValueError)
    assert captured.value.line_number == 731
    assert "731" in str(captured.value) and "secret" not in str(captured.value)


def test_the_cause_is_kept(library: ModuleType) -> None:
    with pytest.raises(library.EventError) as captured:
        library.parse_event("not json")
    assert isinstance(captured.value.__cause__, json.JSONDecodeError)
    assert captured.value.line_number == 1
    with pytest.raises(library.EventError) as captured:
        list(library.read_events([b"\n", b'{"level": "INFO", "message": "\xff"}\n']))
    assert isinstance(captured.value.__cause__, UnicodeDecodeError)
    assert captured.value.line_number == 2


def test_reads_one_line_at_a_time(library: ModuleType) -> None:
    taken = 0

    def lines() -> Iterator[str]:
        nonlocal taken
        for text in (line("info"), "\n", line("error"), "broken\n", "unread\n"):
            taken += 1
            yield text

    events = library.read_events(lines())
    assert taken == 0
    assert (next(events).level, taken) == ("INFO", 1)
    assert (next(events).level, taken) == ("ERROR", 3)
    with pytest.raises(library.EventError, match="4"):
        next(events)
    assert taken == 4


def test_the_summary(library: ModuleType) -> None:
    events = library.read_events(line(level) for level in ("ERROR", "info", "error"))
    summary = library.summarize(events)
    assert summary.total == 3
    assert list(summary.counts.items()) == [
        ("DEBUG", 0),
        ("INFO", 1),
        ("WARNING", 0),
        ("ERROR", 2),
        ("CRITICAL", 0),
    ]
    assert str(summary) == "total=3\nDEBUG=0\nINFO=1\nWARNING=0\nERROR=2\nCRITICAL=0"
    assert library.summarize([]).total == 0
    with pytest.raises(TypeError):
        summary.counts["INFO"] = 5
    with pytest.raises(AttributeError):
        summary.total = 5


def peak(library: ModuleType, count: int) -> int:
    lines = (line("info", f"message {number}") for number in range(count))
    tracemalloc.start()
    try:
        assert library.summarize(library.read_events(lines)).total == count
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def test_memory_does_not_grow_with_the_input(library: ModuleType) -> None:
    peak(library, 10)
    assert peak(library, 20_000) < 3 * peak(library, 500) + 500_000


COMMANDS = [["streamforge"], ["python", "-m", "streamforge"]]


@pytest.mark.parametrize("command", COMMANDS, ids=["script", "module"])
def test_the_command(package: Installed, tmp_path: Path, command: list[str]) -> None:
    source = tmp_path / "events.jsonl"
    source.write_text(line("info") + "\n" + line("error", "größer"), encoding="utf-8")
    result = package.run(*command, "summary", str(source))
    assert (result.returncode, result.stderr) == (0, "")
    assert result.stdout == "total=2\nDEBUG=0\nINFO=1\nWARNING=0\nERROR=1\nCRITICAL=0\n"
    assert package.run(*command, "--version").stdout == "streamforge 1.0.0\n"


def test_the_command_fails_politely(package: Installed, tmp_path: Path) -> None:
    source = tmp_path / "events.jsonl"
    source.write_bytes(line("info").encode() + b'{"level": "secret", "message": ""}\n')
    for file, expected in ((source, "line 2"), (tmp_path / "missing.jsonl", "missing.jsonl")):
        result = package.run("streamforge", "summary", str(file))
        assert (result.returncode, result.stdout) == (1, "")
        assert len(result.stderr.splitlines()) == 1, result.stderr
        assert expected in result.stderr and file.name in result.stderr
        assert "secret" not in result.stderr


def test_a_report_is_replaced_completely_or_not_at_all(package: Installed, tmp_path: Path) -> None:
    source, report = tmp_path / "events.jsonl", tmp_path / "report.txt"
    report.write_text("the old report", encoding="utf-8")
    source.write_text(line("info") + "broken\n", encoding="utf-8")
    command = ("streamforge", "summary", str(source), "--output", str(report))
    assert package.run(*command).returncode == 1
    assert report.read_text(encoding="utf-8") == "the old report"
    assert sorted(path.name for path in tmp_path.iterdir()) == ["events.jsonl", "report.txt"]
    source.write_text(line("info"), encoding="utf-8")
    result = package.run(*command)
    assert (result.returncode, result.stdout) == (0, "")
    assert report.read_text(encoding="utf-8").startswith("total=1\n")
    assert sorted(path.name for path in tmp_path.iterdir()) == ["events.jsonl", "report.txt"]


def test_a_report_that_cannot_be_replaced(package: Installed, tmp_path: Path) -> None:
    source, report = tmp_path / "events.jsonl", tmp_path / "reports"
    source.write_text(line("info"), encoding="utf-8")
    report.mkdir()  # nobody can replace a folder with a file
    result = package.run("streamforge", "summary", str(source), "--output", str(report))
    assert result.returncode == 1 and len(result.stderr.splitlines()) == 1, result.stderr
    assert sorted(path.name for path in tmp_path.iterdir()) == ["events.jsonl", "reports"]


def test_a_report_can_always_be_read(package: Installed, tmp_path: Path) -> None:
    """Somebody may look at the report at any time, so it must never be half written."""
    source, report = tmp_path / "events.jsonl", tmp_path / "report.txt"
    source.write_text(line("info"), encoding="utf-8")
    report.write_text("the old report", encoding="utf-8")
    old = report.stat().st_ino
    result = package.run("streamforge", "summary", str(source), "--output", str(report))
    assert result.returncode == 0
    assert report.stat().st_ino != old, "the old file was opened for writing"


@needs_mypy
def test_types(package: Installed, subject_path: Path) -> None:
    usage = """
from collections.abc import Iterator, Mapping
from streamforge import Event, Level, Summary, parse_event, read_events, summarize

def client(text: list[str], data: list[bytes]) -> None:
    events: Iterator[Event] = read_events(text)
    level: Level = next(events).level
    message: str = next(read_events(data)).message
    summary: Summary = summarize(events)
    counts: Mapping[Level, int] = summary.counts
    parse_event(b"bytes")  # rejected
    read_events([1, 2])  # rejected
    summary.total = 5  # rejected
    summarize(["text"])  # rejected
"""
    assert type_report(package, usage) == []
    assert source_errors(subject_path) == ""


def test_its_own_tests(package: Installed, subject_path: Path) -> None:
    tests = project(subject_path) / "tests"
    assert tests.is_dir() and list(tests.glob("test_*.py")), "there are no tests"
    assert failures(package, tests) == set()


def test_clients(package: Installed) -> None:
    assert failures(package, suite("1.0")) == set()
