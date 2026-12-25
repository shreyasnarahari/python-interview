import asyncio
import json
import re
import tracemalloc
import warnings
from importlib.util import find_spec
from pathlib import Path
from types import ModuleType

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

import check_report
from tests.packages import Installed
from tests.releases import earlier, failures, project, source_errors, suite, type_report

needs_mypy = pytest.mark.skipif(find_spec("mypy") is None, reason="mypy is not installed")
LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


def outcome(line: str) -> tuple[str, ...]:
    """What a line means, written down as simply as possible."""
    try:
        fields = json.loads(line)
    except (ValueError, RecursionError) as error:
        return "error", type(error).__name__
    if not isinstance(fields, dict):
        return "error", "NoneType"
    level, message = fields.get("level"), fields.get("message")
    if not isinstance(level, str) or not isinstance(message, str):
        return "error", "NoneType"
    return ("event", level.upper(), message) if level.upper() in LEVELS else ("error", "ValueError")


def observed(library: ModuleType, line: str) -> tuple[str, ...]:
    try:
        event = library.Event.parse(line, 12)
    except library.EventError as error:
        assert error.line_number == 12
        return "error", type(error.__cause__).__name__
    return "event", str(event.level), event.message


def test_the_package(package: Installed, library: ModuleType, subject_path: Path) -> None:
    assert package.metadata["Version"] == library.__version__ == "1.3.0"
    changes = (project(subject_path) / "CHANGELOG.md").read_text(encoding="utf-8")
    versions = re.findall(r"^## (\S+)", changes, re.MULTILINE)
    assert versions == ["1.3.0", "1.2.0", "1.1.0", "1.0.0"]
    news = changes.partition("## 1.2.0")[0]
    assert "Event.parse" in news and "parse_event" in news and "2.0" in news
    assert "performance" in news.lower(), "say what you have decided"
    assert not [name for name in package.files if "performance" in name]


def test_the_report(subject_path: Path) -> None:
    assert check_report.report_errors(project(subject_path) / "performance") == []


GOOD = '{"level": "INFO", "message": "hello"}'
STRANGE = [
    f"\ufeff{GOOD}",
    f"\xa0{GOOD}",
    f"{GOOD}\xa0",
    f"\x0b{GOOD}",
    f"{GOOD}\x1c",
    f" \t\r\n{GOOD} \t\r\n",
    f"{GOOD}{GOOD}",
    f"{GOOD} x",
    f"{GOOD},",
    "[" * 1_000_000,  # since 3.14, the limit depends on the stack: 100,000 fit into 16 MB
    "NaN",
    '"INFO"',
    '{"level": "INFO", "message": "a", "message": "b"}',
    '{"level": "ınfo", "message": "a"}',
    '{"level": "INFO", "message": "a\tb"}',
    '{"level": "INFO", "message": "\\ud800"}',
]


@pytest.mark.parametrize("line", STRANGE, ids=range(len(STRANGE)))
def test_strange_lines_mean_the_same(library: ModuleType, line: str) -> None:
    assert observed(library, line) == outcome(line)


@settings(
    max_examples=300,
    derandomize=True,
    database=None,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)
@given(
    before=st.text(" \t\r\n\xa0\ufeff\x0b,", max_size=2),
    fields=st.dictionaries(
        st.sampled_from(["level", "message", "host"]),
        st.sampled_from(["info", "ERROR", "debug", "", "hello", 1, None, ["INFO"]]),
    ),
    after=st.text(" \t\r\n\xa0\x1c}x", max_size=2),
)
def test_all_lines_mean_the_same(
    library: ModuleType, before: str, fields: dict[str, object], after: str
) -> None:
    line = f"{before}{json.dumps(fields)}{after}"
    assert observed(library, line) == outcome(line)


def peak(library: ModuleType, count: int) -> int:
    lines = (f'{{"level": "INFO", "message": "message {number}"}}' for number in range(count))
    tracemalloc.start()
    try:
        assert library.summarize(library.read_events(lines)).total == count
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


@pytest.mark.keeps
def test_memory_does_not_grow_with_the_input(library: ModuleType) -> None:
    peak(library, 10)
    assert peak(library, 20_000) < 3 * peak(library, 500) + 500_000


def test_the_old_function_warns_its_caller(library: ModuleType) -> None:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        event = library.parse_event(GOOD, 3)
    assert event == library.Event.parse(GOOD)
    [warning] = caught
    assert (warning.category, warning.filename) == (DeprecationWarning, __file__)
    text = str(warning.message)
    assert all(part in text for part in ("Event.parse", "1.3", "2.0")), text
    with pytest.warns(DeprecationWarning), pytest.raises(library.EventError, match="line 9"):
        library.parse_event("broken", line_number=9)


def test_nobody_else_is_warned(library: ModuleType, package: Installed, tmp_path: Path) -> None:
    class Transport:
        async def fetch(self, key: str) -> str:
            return GOOD

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        assert library.Event.parse(GOOD).message == "hello"
        assert len(list(library.read_events([GOOD, GOOD.encode()]))) == 2
        assert len(asyncio.run(library.Pipeline(Transport()).run(["a"]))) == 1
    # Newer versions of Python have warnings of their own; those are for release 2.0.
    assert not [item for item in caught if "parse_event" in str(item.message)]
    source = tmp_path / "events.jsonl"
    source.write_text(GOOD, encoding="utf-8")
    code = "import sys; from streamforge.cli import main; sys.exit(main())"
    command = ["-W", "always::DeprecationWarning", "-c", code, "summary", str(source)]
    assert "parse_event" not in package.run("python", *command).stderr


@needs_mypy
def test_types(package: Installed, subject_path: Path) -> None:
    usage = """
from streamforge import Event, parse_event

event: Event = Event.parse("", line_number=3)
old: Event = parse_event("", 3)
Event.parse(b"")  # rejected
"""
    assert type_report(package, usage) == []
    assert source_errors(subject_path) == ""


def test_its_own_tests(package: Installed, subject_path: Path) -> None:
    folder = project(subject_path) / "tests"
    assert "Event.parse" in "".join(path.read_text("utf-8") for path in folder.glob("test_*.py"))
    assert failures(package, folder) == set()


@pytest.mark.keeps
@pytest.mark.parametrize("name", earlier("1.3"))
def test_earlier_clients(package: Installed, name: str) -> None:
    assert failures(package, suite(name)) == set()


def test_clients(package: Installed) -> None:
    assert failures(package, suite("1.3")) == set()
