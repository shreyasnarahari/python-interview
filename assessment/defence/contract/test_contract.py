import json
import re
import tomllib
import tracemalloc
from datetime import UTC, datetime, timedelta, timezone
from importlib.util import find_spec
from pathlib import Path
from types import ModuleType

import pytest

from course_layout import RELEASES, ROOT
from tests.packages import Installed
from tests.releases import failures, project, source_errors, suite, together, type_report

needs_mypy = pytest.mark.skipif(find_spec("mypy") is None, reason="mypy is not installed")
BREAKS = tomllib.loads((ROOT / "system/2.0/contract/breaks.toml").read_text("utf-8"))["break"]
EXPECTED = {
    name: {test for item in BREAKS for test in item["tests"].get(name, [])} for name in RELEASES
}
DIMENSIONS = [
    "Interface and invariants",
    "Correctness under failure",
    "Resources",
    "Types and maintainability",
    "Verification",
    "Observability",
    "Packaging",
    "Evolution",
    "Judgment",
]
WRONG_TIMES = [1735080000, None, "", "secret", "2026-12-24T23:10:05", "2026-12-24", ["x"], True]


def line(time: object = ..., level: str = "INFO") -> str:
    fields = {"level": level, "message": "hello"}
    return json.dumps(fields if time is ... else {**fields, "time": time}) + "\n"


def test_the_package(package: Installed, library: ModuleType, subject_path: Path) -> None:
    assert package.metadata["Version"] == library.__version__ == "2.1.0"
    changes = (project(subject_path) / "CHANGELOG.md").read_text(encoding="utf-8")
    assert re.findall(r"^## (\S+)", changes, re.MULTILINE)[:2] == ["2.1.0", "2.0.0"]
    assert "--since" in changes.partition("## 2.0.0")[0]


def test_events_have_a_time(library: ModuleType) -> None:
    level = library.Level.INFO
    moment = datetime(2026, 12, 24, 23, 10, 5, tzinfo=timezone(timedelta(hours=1)))
    assert library.Event(level, "hello").time is None
    assert library.Event(level, "hello", moment) == library.Event(level, "hello", time=moment)
    [event] = library.read_events([line("2026-12-24T23:10:05+01:00")], times=True)
    assert event == library.Event(level, "hello", moment)
    assert library.Event.parse(line("2026-12-24T22:10:05Z"), times=True).time == moment


@pytest.mark.keeps
def test_without_the_option_nothing_changes(library: ModuleType) -> None:
    for time in (*WRONG_TIMES, "2026-12-24T23:10:05+01:00", ...):
        expected = library.Event(library.Level.INFO, "hello")
        assert list(library.read_events([line(time)])) == [expected], time
        assert library.Event.parse(line(time)) == expected


@pytest.mark.parametrize("time", [..., *WRONG_TIMES], ids=str)
def test_wrong_times(library: ModuleType, time: object) -> None:
    with pytest.raises(library.EventError, match="line 2") as caught:
        list(library.read_events([line("2026-12-24T23:10:05Z"), line(time)], times=True))
    assert caught.value.line_number == 2 and "secret" not in str(caught.value)


HOURS = [line(f"2026-12-24T{hour:02}:00:00Z") for hour in (20, 21, 22, 23)]


@pytest.mark.parametrize(
    ("options", "total"),
    [
        (["--since", "2026-12-24T21:00:00Z"], 3),
        (["--until", "2026-12-24T21:00:00Z"], 1),
        (["--since", "2026-12-24T22:00:00+01:00", "--until", "2026-12-24T23:00:00Z"], 2),
        (["--since", "2027-01-01T00:00:00Z"], 0),
    ],
)
def test_the_interval(package: Installed, tmp_path: Path, options: list[str], total: int) -> None:
    source = tmp_path / "events.jsonl"
    source.write_text("".join(HOURS), encoding="utf-8")
    result = package.run("streamforge", "summary", str(source), *options)
    assert (result.returncode, result.stderr) == (0, "")
    assert result.stdout.startswith(f"total={total}\n")


def test_mistakes_of_the_user(package: Installed, tmp_path: Path) -> None:
    source, since = tmp_path / "events.jsonl", "2026-12-24T21:00:00Z"
    source.write_text(HOURS[0] + line(1735080000), encoding="utf-8")
    assert package.run("streamforge", "summary", str(source)).stdout.startswith("total=2\n")
    result = package.run("streamforge", "summary", str(source), "--since", since)
    assert (result.returncode, result.stdout) == (1, "")
    assert "line 2" in result.stderr and "1735080000" not in result.stderr
    assert len(result.stderr.splitlines()) == 1
    for wrong in ("yesterday", "2026-12-24T21:00:00"):
        for option in ("--since", "--until"):
            result = package.run("streamforge", "summary", str(source), option, wrong)
            assert result.returncode == 2 and wrong in result.stderr
            assert "Traceback" not in result.stderr


def test_plugins_of_2_0(subject_path: Path, tmp_path: Path) -> None:
    """This plugin was written for 2.0. It knows two fields, and builds a new event from them."""
    package = together(subject_path, Path(__file__).with_name("old_plugin"))
    source = tmp_path / "events.jsonl"
    source.write_text("".join(HOURS), encoding="utf-8")
    command = ("streamforge", "summary", str(source), "--plugin", "calm")
    result = package.run(*command, "--since", "2026-12-24T22:00:00Z")
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("total=2\nDEBUG=2\n")


def test_memory_does_not_grow_with_the_input(library: ModuleType) -> None:
    def peak(count: int) -> int:
        start = datetime(2026, 1, 1, tzinfo=UTC)
        lines = (line((start + timedelta(seconds=n)).isoformat()) for n in range(count))
        tracemalloc.start()
        try:
            assert library.summarize(library.read_events(lines, times=True)).total == count
            return tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()

    peak(10)
    assert peak(20_000) < 3 * peak(500) + 500_000


@pytest.mark.keeps
@pytest.mark.parametrize("name", RELEASES)
def test_earlier_clients(package: Installed, name: str) -> None:
    assert failures(package, suite(name)) == EXPECTED[name]


@needs_mypy
def test_types(package: Installed, subject_path: Path) -> None:
    usage = """
from datetime import datetime
from streamforge import Event, Level, read_events

event = Event(Level.INFO, "hello")
time: datetime | None = event.time
for each in read_events([b""], times=True):
    each.time.year  # rejected
read_events([""], True)  # rejected
Event(Level.INFO, "hello", "2026-12-24")  # rejected
"""
    assert type_report(package, usage) == []
    assert source_errors(subject_path) == ""


def test_its_own_tests(package: Installed, subject_path: Path) -> None:
    folder = project(subject_path) / "tests"
    text = "".join(path.read_text("utf-8") for path in folder.glob("test_*.py"))
    assert "times=True" in text and "--since" in text
    assert failures(package, folder) == set()


def test_the_defence_is_complete(subject_path: Path) -> None:
    text = (project(subject_path) / "DEFENCE.md").read_text(encoding="utf-8")
    parts = re.split(r"^## (.+)$", text, flags=re.MULTILINE)
    sections = dict(zip(parts[1::2], parts[2::2], strict=True))
    assert list(sections) == DIMENSIONS
    short = [name for name, content in sections.items() if len(content.split()) < 40]
    assert short == [], "say more, with evidence"
    assert re.search(r"\btest_\w+", sections["Verification"]), "name your tests"
