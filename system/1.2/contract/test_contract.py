import asyncio
import re
import sys
from collections.abc import AsyncGenerator, Generator
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest

from tests.packages import Installed
from tests.releases import (
    earlier,
    failures,
    imported,
    project,
    source_errors,
    suite,
    together,
    type_report,
)

needs_mypy = pytest.mark.skipif(find_spec("mypy") is None, reason="mypy is not installed")
PLUGINS = Path(__file__).with_name("plugins")
REDACT, TROUBLES, TWIN = PLUGINS / "redact", PLUGINS / "troubles", PLUGINS / "twin"
NEW = {"Discovery", "Plugin", "PluginError", "TransformError", "discover", "load_plugin"}
NEW |= {"transform", "transform_async"}
MODULE = "a_module_with_plugins"


class InjectedError(Exception):
    """Raised by a test; no submission can raise it by accident."""


class Append:
    def __init__(self, name: str, suffix: str) -> None:
        self.name = name
        self.suffix = suffix

    def transform(self, event: Any) -> Any:
        return replace(event, message=f"{event.message}{self.suffix}")


class Broken:
    name = "broken"

    def transform(self, event: Any) -> Any:
        raise InjectedError(event.message)


class Source:
    """Two events, with a note of how many were taken and whether the source was closed."""

    def __init__(self, library: ModuleType, error: Exception | None = None) -> None:
        self.events = [library.Event(library.Level.INFO, text) for text in ("zero", "one")]
        self.error = error
        self.taken, self.closed = 0, False

    def sync(self) -> Generator[Any]:
        try:
            for event in self.events:
                self.taken += 1
                yield event
            if self.error is not None:
                raise self.error
        finally:
            self.closed = True

    async def asynchronous(self) -> AsyncGenerator[Any]:
        try:
            for event in self.events:
                self.taken += 1
                yield event
            if self.error is not None:
                raise self.error
        finally:
            await asyncio.sleep(0)
            self.closed = True


@pytest.fixture
def module(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """The namespace of an importable module, for a test to fill with plugins."""
    found = ModuleType(MODULE)
    monkeypatch.setitem(sys.modules, MODULE, found)
    return vars(found)


@pytest.fixture
def events_file(tmp_path: Path) -> str:
    source = tmp_path / "events.jsonl"
    source.write_text('{"level": "INFO", "message": "card 4711"}\n', encoding="utf-8")
    return str(source)


def test_the_package(package: Installed, library: ModuleType, subject_path: Path) -> None:
    assert package.metadata["Version"] == library.__version__ == "1.2.0"
    changes = (project(subject_path) / "CHANGELOG.md").read_text(encoding="utf-8")
    assert re.findall(r"^## (\S+)", changes, re.MULTILINE) == ["1.2.0", "1.1.0", "1.0.0"]
    assert NEW <= set(library.__all__)


def test_its_own_plugins(package: Installed, library: ModuleType) -> None:
    found = library.discover()
    assert (list(found.plugins), dict(found.failures)) == (["strip", "uppercase"], {})
    with pytest.raises(TypeError):
        found.plugins["mine"] = None
    event = library.Event(library.Level.INFO, " hello ")
    names = {name: library.load_plugin(name).transform(event).message for name in found.plugins}
    assert names == {"strip": "hello", "uppercase": " HELLO "}
    result = package.run("streamforge", "plugins")
    assert (result.returncode, result.stdout) == (0, "strip: ok\nuppercase: ok\n")


def test_a_second_package_brings_a_plugin(subject_path: Path, events_file: str) -> None:
    package = together(subject_path, REDACT)
    code = """
from streamforge import Event, Level, discover, load_plugin, transform
assert list(discover().plugins) == ["redact", "strip", "uppercase"]
[event] = transform([Event(Level.INFO, "card 4711")], [load_plugin("redact")])
print(event.message)
"""
    result = package.run("python", "-c", code)
    assert (result.returncode, result.stdout) == (0, "card ####\n"), result.stderr
    result = package.run("streamforge", "summary", events_file, "--plugin", "redact")
    assert result.returncode == 0 and result.stdout.startswith("total=1\n")
    assert package.run("streamforge", "plugins").stdout == "redact: ok\nstrip: ok\nuppercase: ok\n"


def test_broken_plugins_stay_alone(subject_path: Path) -> None:
    package = together(subject_path, TROUBLES, REDACT)
    result = package.run("streamforge", "plugins")
    assert result.returncode == 1
    lines = dict(line.split(": ", 1) for line in result.stdout.splitlines())
    assert list(lines) == [
        "a-missing-library",
        "a-typo",
        "fails",
        "no-name",
        "raise-level",
        "redact",
        "strip",
        "uppercase",
    ]
    assert lines["a-missing-library"].startswith("import: ModuleNotFoundError")
    assert "a_library_that_nobody_has" in lines["a-missing-library"]
    assert lines["a-typo"].startswith("attribute: ") and "plugni" in lines["a-typo"]
    assert lines["no-name"].startswith("validate: ")
    assert {lines[name] for name in ("fails", "raise-level", "redact", "strip")} == {"ok"}


def test_one_name_in_two_packages(subject_path: Path, events_file: str) -> None:
    package = together(subject_path, REDACT, TWIN)
    code = """
import streamforge
found = streamforge.discover()
assert list(found.plugins) == ["strip", "uppercase"] and list(found.failures) == ["redact"]
try:
    streamforge.load_plugin("redact")
except streamforge.PluginError as error:
    print(error.stage, "streamforge-redact" in str(error), "another-redact" in str(error))
"""
    result = package.run("python", "-c", code)
    assert result.stdout == "find True True\n", result.stdout + result.stderr
    assert package.run("streamforge", "summary", events_file, "--plugin", "redact").returncode == 1


def test_nothing_is_imported_unasked(subject_path: Path, events_file: str) -> None:
    package = together(subject_path, TROUBLES, REDACT)
    for options in ([], ["--plugin", "strip"], ["--plugin", "redact"]):
        result = package.run("streamforge", "summary", events_file, *options)
        assert (result.returncode, result.stderr) == (0, ""), "another plugin was imported"


def test_the_option_of_the_command(subject_path: Path, events_file: str) -> None:
    package = together(subject_path, TROUBLES, REDACT)
    command = ("streamforge", "summary", events_file, "--plugin")
    result = package.run(*command, "strip", "--plugin", "raise-level")
    assert "INFO=0" in result.stdout and "CRITICAL=1" in result.stdout
    for name in ("a-missing-library", "no-name", "nobody", "fails"):
        result = package.run(*command, name)
        errors = [line for line in result.stderr.splitlines() if "was imported" not in line]
        assert (result.returncode, result.stdout, len(errors)) == (1, "", 1), result.stderr
        assert name in errors[0] and "4711" not in errors[0]


def test_the_order_of_installation_does_not_matter(
    package: Installed, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    names = ["zebra", "apple", "melon"]
    for number, name in enumerate(names):
        folder = tmp_path / f"{number}"
        (folder / f"{name}-1.0.dist-info").mkdir(parents=True)
        (folder / f"{name}-1.0.dist-info" / "METADATA").write_text(f"Name: {name}\nVersion: 1.0\n")
        (folder / f"{name}-1.0.dist-info" / "entry_points.txt").write_text(
            f"[streamforge.plugins]\n{name} = {name}_plugin\n{name}-2 = {name}_plugin:x\n"
        )
        (folder / f"{name}_plugin.py").write_text(
            f"class Plugin:\n    name = '{name}'\n    transform = staticmethod(len)\nx = Plugin()\n"
        )
        monkeypatch.syspath_prepend(str(folder))
    with imported(package) as library:
        found = library.discover()
    assert list(found.plugins) == ["apple-2", "melon-2", "strip", "uppercase", "zebra-2"]
    assert list(found.failures) == ["apple", "melon", "zebra"]


@pytest.mark.parametrize(
    ("spec", "stage", "cause"),
    [
        ("", "parse", None),
        (":plugin", "parse", None),
        (f"{MODULE}:", "parse", None),
        (f"{MODULE}:a:b", "parse", None),
        ("no-such-name", "find", None),
        ("a_module_that_is_missing:plugin", "import", ModuleNotFoundError),
        (f"{MODULE}:missing", "attribute", AttributeError),
        (f"{MODULE}:nameless", "validate", None),
        (f"{MODULE}:not_callable", "validate", None),
        (f"{MODULE}:number", "validate", None),
    ],
)
def test_the_stage_that_failed(
    library: ModuleType,
    module: dict[str, Any],
    spec: str,
    stage: str,
    cause: type[Exception] | None,
) -> None:
    module["nameless"] = SimpleNamespace(name=" ", transform=lambda event: event)
    module["not_callable"] = SimpleNamespace(name="broken", transform=None)
    module["number"] = 5
    with pytest.raises(library.PluginError) as captured:
        library.load_plugin(spec)
    assert (captured.value.spec, captured.value.stage) == (spec, stage)
    if cause is not None:
        assert isinstance(captured.value.__cause__, cause)


def test_plugins_by_their_place(library: ModuleType, module: dict[str, Any]) -> None:
    module["first"] = Append("first", "-a")
    module["group"] = SimpleNamespace(second=Append("second", "-b"))
    assert library.load_plugin(f"{MODULE}:first") is module["first"]
    assert library.load_plugin(f"{MODULE}:group.second") is module["group"].second


def test_an_interrupt_is_not_a_failure(
    library: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "interrupted_plugin.py").write_text("raise KeyboardInterrupt\n", encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    with pytest.raises(KeyboardInterrupt):
        library.load_plugin("interrupted_plugin:plugin")

    class Interrupted:
        name = "interrupted"

        def transform(self, event: Any) -> Any:
            raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        list(library.transform(Source(library).sync(), [Interrupted()]))


STAGES = [Append("first", "-a"), Append("second", "-b")]


def test_streams_are_lazy_and_keep_the_order(library: ModuleType) -> None:
    source = Source(library)
    stream = library.transform(source.sync(), iter(STAGES))
    assert source.taken == 0
    assert next(stream).message == "zero-a-b"
    assert (source.taken, source.closed) == (1, False)
    assert [event.message for event in stream] == ["one-a-b"]
    assert source.closed
    assert list(library.transform([], STAGES)) == []
    assert list(library.transform(source.events, [])) == source.events


async def test_asynchronous_streams_do_the_same(library: ModuleType) -> None:
    source = Source(library)
    stream = library.transform_async(source.asynchronous(), iter(STAGES))
    assert source.taken == 0
    assert (await anext(stream)).message == "zero-a-b"
    assert (source.taken, source.closed) == (1, False)
    assert [event.message async for event in stream] == ["one-a-b"]
    assert source.closed


async def test_ending_early_closes_the_source(library: ModuleType) -> None:
    source, other = Source(library), Source(library)
    events, other_events = source.sync(), other.asynchronous()  # keep them, so nobody else closes
    stream, other_stream = library.transform(events, []), library.transform_async(other_events, [])
    next(stream)
    await anext(other_stream)
    assert (source.closed, other.closed) == (False, False)
    stream.close()
    await other_stream.aclose()
    assert (source.closed, other.closed) == (True, True)


@pytest.mark.parametrize("where", ["in the source", "in the client"])
async def test_cancelling_closes_the_source(library: ModuleType, where: str) -> None:
    waiting, closed = asyncio.Event(), asyncio.Event()

    async def wait_for_ever() -> None:
        waiting.set()
        await asyncio.Event().wait()

    async def endless() -> AsyncGenerator[Any]:
        try:
            yield library.Event(library.Level.INFO, "zero")
            await wait_for_ever()
        finally:
            closed.set()

    events = endless()  # this name keeps the source, so that nobody else closes it

    async def client() -> None:
        stream = library.transform_async(events, [])
        try:
            async for _ in stream:
                if where == "in the client":
                    await wait_for_ever()
        finally:
            await stream.aclose()

    task = asyncio.create_task(client())
    await asyncio.wait_for(waiting.wait(), timeout=1)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert closed.is_set()


async def test_a_plugin_that_fails(library: ModuleType) -> None:
    source, other = Source(library), Source(library)
    events, other_events = source.sync(), other.asynchronous()
    with pytest.raises(library.TransformError) as failure:
        list(library.transform(events, [STAGES[0], Broken()]))
    with pytest.raises(library.TransformError) as other_failure:
        await anext(library.transform_async(other_events, [Broken()]))
    for error in (failure.value, other_failure.value):
        assert (error.plugin, error.position) == ("broken", 0)
        assert isinstance(error.__cause__, InjectedError)
        assert "broken" in str(error) and "0" in str(error) and "zero" not in str(error)
    assert source.closed and other.closed


async def test_the_position_of_a_later_event(library: ModuleType) -> None:
    def fail_for_one(event: Any) -> Any:
        return event if event.message == "zero" else 1 / 0

    plugin = SimpleNamespace(name="picky", transform=fail_for_one)
    with pytest.raises(library.TransformError) as failure:
        list(library.transform(Source(library).sync(), [plugin]))
    with pytest.raises(library.TransformError) as other_failure:
        [event async for event in library.transform_async(Source(library).asynchronous(), [plugin])]
    assert (failure.value.position, other_failure.value.position) == (1, 1)


def test_a_plugin_that_returns_something_else(library: ModuleType) -> None:
    stream = library.transform(
        Source(library).sync(), [SimpleNamespace(name="none", transform=lambda _: None)]
    )
    with pytest.raises(library.TransformError, match="none") as failure:
        next(stream)
    assert isinstance(failure.value.__cause__, TypeError)


async def test_errors_of_the_source_come_through(library: ModuleType) -> None:
    with pytest.raises(InjectedError):
        list(library.transform(Source(library, InjectedError()).sync(), STAGES))
    with pytest.raises(InjectedError):
        source = Source(library, InjectedError()).asynchronous()
        [event async for event in library.transform_async(source, STAGES)]


@needs_mypy
def test_types(package: Installed, subject_path: Path) -> None:
    usage = """
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass
from streamforge import Event, Plugin, discover, load_plugin, transform, transform_async

@dataclass(frozen=True)
class Mine:
    name: str = "mine"
    def transform(self, event: Event) -> Event:
        return event

class Wrong:
    name = "wrong"
    def transform(self, event: Event) -> str:
        return ""

def client(events: list[Event], later: AsyncIterator[Event]) -> None:
    plugins: list[Plugin] = [Mine(), load_plugin("strip"), *discover().plugins.values()]
    changed: Iterator[Event] = transform(events, plugins)
    changed_later: AsyncIterator[Event] = transform_async(later, plugins)
    transform(events, [Wrong()])  # rejected
    transform(later, plugins)  # rejected
    transform(["text"], plugins)  # rejected
"""
    assert type_report(package, usage) == []
    assert source_errors(subject_path) == ""


def test_its_own_tests(package: Installed, subject_path: Path) -> None:
    folder = project(subject_path) / "tests"
    assert "load_plugin" in "".join(path.read_text("utf-8") for path in folder.glob("test_*.py"))
    assert failures(package, folder) == set()


@pytest.mark.keeps
@pytest.mark.parametrize("name", earlier("1.2"))
def test_earlier_clients(package: Installed, name: str) -> None:
    assert failures(package, suite(name)) == set()


def test_clients(package: Installed) -> None:
    assert failures(package, suite("1.2")) == set()
