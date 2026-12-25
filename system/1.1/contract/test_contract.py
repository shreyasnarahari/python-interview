import asyncio
import json
import logging
import random
import re
from collections import Counter
from collections.abc import Callable, Coroutine, Iterator
from importlib.util import find_spec
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from tests.concurrency import within
from tests.packages import Installed
from tests.releases import earlier, failures, project, source_errors, suite, type_report

needs_mypy = pytest.mark.skipif(find_spec("mypy") is None, reason="mypy is not installed")
NEW = {"FetchError", "Pipeline", "PipelineError", "TransientError", "Transport"}
SECRET = "a secret message"


async def turns(count: int) -> None:
    for _ in range(count):
        await asyncio.sleep(0)


def line(key: str) -> str:
    return json.dumps({"level": "INFO", "message": key})


class InjectedError(Exception):
    """Raised by a test; no submission can raise it by accident."""


class FakeTransport:
    """Counts what happens. "work" decides what one attempt does before the answer comes."""

    def __init__(self, work: Callable[[str, int], Coroutine[Any, Any, None]] | None = None) -> None:
        self.work = work
        self.attempts: Counter[str] = Counter()
        self.running = self.most = self.started = self.ended = 0

    async def fetch(self, key: str) -> str:
        self.attempts[key] += 1
        self.started += 1
        self.running += 1
        self.most = max(self.most, self.running)
        try:
            if self.work is not None:
                await self.work(key, self.attempts[key])
            return line(key)
        finally:
            try:
                await turns(2)  # closing a connection takes a moment, too
            finally:
                self.running -= 1
                self.ended += 1


def other_tasks() -> set[asyncio.Task[Any]]:
    return {task for task in asyncio.all_tasks() if task is not asyncio.current_task()}


async def failure(library: ModuleType, operation: Coroutine[Any, Any, Any]) -> list[BaseException]:
    """The errors in the group of the PipelineError that must come."""
    with pytest.raises(library.PipelineError) as caught:
        await within(2, operation)
    assert isinstance(caught.value.__cause__, ExceptionGroup)
    return list(caught.value.__cause__.exceptions)


def test_the_package(package: Installed, library: ModuleType, subject_path: Path) -> None:
    assert package.metadata["Version"] == library.__version__ == "1.1.0"
    changes = (project(subject_path) / "CHANGELOG.md").read_text(encoding="utf-8")
    assert re.findall(r"^## (\S+)", changes, re.MULTILINE) == ["1.1.0", "1.0.0"]
    assert NEW <= set(library.__all__)


def test_only_what_users_need_is_public(library: ModuleType) -> None:
    pipeline = library.Pipeline(FakeTransport())
    assert [name for name in dir(pipeline) if not name.startswith("_")] == ["run"]


async def test_events_in_the_order_of_the_keys(library: ModuleType) -> None:
    async def work(key: str, attempt: int) -> None:
        await turns(9 if key == "c" else 1)
        if attempt == 1 and key == "a":
            raise library.TransientError

    transport = FakeTransport(work)
    pipeline = library.Pipeline(transport, retry_delay=0)
    for _ in range(2):
        transport.attempts.clear()
        events = await pipeline.run(iter(["c", "a", "b", "a"]))
        assert [event.message for event in events] == ["c", "a", "b", "a"]
        assert transport.attempts["c"] == 1
    assert await pipeline.run([]) == []


async def test_as_many_fetches_as_allowed(library: ModuleType) -> None:
    gate = asyncio.Event()

    async def wait(key: str, attempt: int) -> None:
        await gate.wait()

    transport = FakeTransport(wait)
    run = asyncio.create_task(library.Pipeline(transport, workers=3).run(map(str, range(7))))
    await turns(100)
    assert transport.running == 3
    gate.set()
    assert len(await within(1, run)) == 7
    assert transport.most == 3


async def test_keys_are_taken_only_as_needed(library: ModuleType) -> None:
    taken, gate = 0, asyncio.Event()

    def keys() -> Iterator[str]:
        nonlocal taken
        while taken < 200:
            taken += 1
            yield str(taken)

    async def wait(key: str, attempt: int) -> None:
        await gate.wait()

    pipeline = library.Pipeline(FakeTransport(wait), workers=2, capacity=3)
    run = asyncio.create_task(pipeline.run(keys()))
    await turns(100)
    assert 2 <= taken <= 6, "two are fetched, three wait, and one may wait for a place"
    gate.set()
    assert len(await within(2, run)) == 200


async def test_transient_failures_are_repeated(library: ModuleType) -> None:
    async def fail(key: str, attempt: int) -> None:
        raise library.TransientError(SECRET)

    transport = FakeTransport(fail)
    pipeline = library.Pipeline(transport, attempts=3, retry_delay=0)
    [error] = await failure(library, pipeline.run(["a"]))
    assert isinstance(error, library.FetchError)
    assert (error.key, error.attempts, transport.attempts["a"]) == ("a", 3, 3)
    assert isinstance(error.__cause__, library.TransientError)
    assert "a" in str(error) and SECRET not in str(error)


async def test_slow_attempts_are_repeated(library: ModuleType) -> None:
    async def slow_at_first(key: str, attempt: int) -> None:
        await asyncio.sleep(0 if attempt == 3 else 60)

    transport = FakeTransport(slow_at_first)
    pipeline = library.Pipeline(transport, attempts=3, timeout=0.03, retry_delay=0)
    [event] = await within(2, pipeline.run(["a"]))
    assert event.message == "a" and transport.attempts["a"] == 3


@pytest.mark.parametrize("kind", ["error", "not an event"])
async def test_other_failures_are_not_repeated(library: ModuleType, kind: str) -> None:
    class Broken(FakeTransport):
        async def fetch(self, key: str) -> str:
            await super().fetch(key)
            if kind == "error":
                raise InjectedError(SECRET)
            return f'{{"level": "{SECRET}", "message": ""}}'

    transport = Broken()
    pipeline = library.Pipeline(transport, retry_delay=0)
    [error] = await failure(library, pipeline.run(["a"]))
    assert isinstance(error, library.FetchError)
    assert (error.key, error.attempts, transport.attempts["a"]) == ("a", 1, 1)
    expected = InjectedError if kind == "error" else library.EventError
    assert isinstance(error.__cause__, expected)
    assert SECRET not in str(error)


async def test_a_failure_stops_the_others(library: ModuleType) -> None:
    async def second_fails(key: str, attempt: int) -> None:
        await turns(5)
        if key == "1":
            raise InjectedError
        await asyncio.sleep(60)

    before, transport = other_tasks(), FakeTransport(second_fails)
    errors = await failure(library, library.Pipeline(transport, workers=3).run("012345"))
    assert [error.key for error in errors if isinstance(error, library.FetchError)] == ["1"]
    assert transport.running == 0 and transport.started == 3
    assert other_tasks() == before


async def test_an_error_of_the_keys(library: ModuleType) -> None:
    def keys() -> Iterator[str]:
        yield "a"
        raise InjectedError

    async def forever(key: str, attempt: int) -> None:
        await asyncio.sleep(60)

    transport = FakeTransport(forever)
    errors = await failure(library, library.Pipeline(transport, timeout=90).run(keys()))
    assert any(isinstance(error, InjectedError) for error in errors)
    assert transport.running == 0


@pytest.mark.parametrize(("keys", "workers"), [("ab", 2), ("abc", 2), ("ab", 1), ("b", 1)])
async def test_a_fetch_that_cancels_itself(library: ModuleType, keys: str, workers: int) -> None:
    async def cancelled(key: str, attempt: int) -> None:
        await turns(1)
        if key == "b":
            raise asyncio.CancelledError

    pipeline = library.Pipeline(FakeTransport(cancelled), workers=workers)
    [error] = await failure(library, pipeline.run(keys))
    assert isinstance(error, library.FetchError) and error.key == "b"


async def test_cancelling_at_any_turn(library: ModuleType) -> None:
    """After a cancellation, nothing runs any more, wherever it hits."""
    before = other_tasks()

    async def work(key: str, attempt: int) -> None:
        await turns(int(key) % 5)
        if attempt == 1 and int(key) % 3 == 0:
            raise library.TransientError

    for turn in range(1, 80):
        transport = FakeTransport(work)
        pipeline = library.Pipeline(transport, workers=3, capacity=2, retry_delay=0)
        run = asyncio.create_task(pipeline.run(map(str, range(1_000))))
        await turns(turn)
        run.cancel()
        with pytest.raises(asyncio.CancelledError):
            await within(1, run)
        assert transport.running == 0, f"a fetch still runs after cancelling at turn {turn}"
        assert transport.started == transport.ended
        assert other_tasks() == before, f"a task is left after cancelling at turn {turn}"


async def test_cancelling_during_a_long_delay(library: ModuleType) -> None:
    async def fail(key: str, attempt: int) -> None:
        raise library.TransientError

    transport = FakeTransport(fail)
    run = asyncio.create_task(library.Pipeline(transport, retry_delay=60).run(["a"]))
    await turns(50)
    assert not run.done() and transport.attempts["a"] == 1
    run.cancel()
    with pytest.raises(asyncio.CancelledError):
        await within(1, run)


async def test_nothing_is_lost_under_random_load(library: ModuleType) -> None:
    for seed in range(60):
        chance = random.Random(seed)
        size, workers = chance.randint(0, 40), chance.randint(1, 6)
        needed = [chance.choice([1, 1, 1, 2, 3]) for _ in range(size)]
        pauses = [chance.randint(0, 6) for _ in range(size)]
        fails_at = chance.choice([None, chance.randrange(size)]) if size else None

        async def work(
            key: str, attempt: int, needed: Any = needed, pauses: Any = pauses, bad: Any = fails_at
        ) -> None:
            await turns(pauses[int(key)])
            if int(key) == bad:
                raise InjectedError
            if attempt < needed[int(key)]:
                raise library.TransientError

        transport = FakeTransport(work)
        capacity = chance.randint(1, 5)
        pipeline = library.Pipeline(transport, workers=workers, capacity=capacity, retry_delay=0)
        keys = [str(number) for number in range(size)]
        try:
            events = await within(5, pipeline.run(keys))
        except library.PipelineError:
            assert fails_at is not None, seed
        else:
            assert fails_at is None, seed
            assert [event.message for event in events] == keys, seed
            assert [transport.attempts[key] for key in keys] == needed, seed
        assert transport.most <= workers, seed
        assert transport.running == 0 and transport.started == transport.ended, seed


async def test_repetitions_are_logged(
    library: ModuleType, caplog: pytest.LogCaptureFixture
) -> None:
    async def fail_once(key: str, attempt: int) -> None:
        if attempt == 1:
            raise library.TransientError(SECRET)

    class Secretive(FakeTransport):
        async def fetch(self, key: str) -> str:
            await super().fetch(key)
            return line(SECRET)

    pipeline = library.Pipeline(Secretive(fail_once), retry_delay=0)
    with caplog.at_level(logging.DEBUG):
        await pipeline.run(["key-17"], operation="nightly-5")
    records = [record for record in caplog.records if record.name == "streamforge"]
    [warning] = [record for record in records if record.levelno == logging.WARNING]
    text = warning.getMessage()
    assert all(part in text for part in ("nightly-5", "key-17", "1", "TransientError")), text
    assert SECRET not in caplog.text


@pytest.mark.parametrize(
    "options",
    [
        {"workers": 0},
        {"capacity": 0},
        {"attempts": 0},
        {"timeout": 0},
        {"timeout": -1.0},
        {"retry_delay": -0.1},
    ],
    ids=str,
)
def test_impossible_options(library: ModuleType, options: dict[str, float]) -> None:
    with pytest.raises(ValueError):
        library.Pipeline(FakeTransport(), **options)


def test_impossible_transports(library: ModuleType) -> None:
    class Synchronous:
        def fetch(self, key: str) -> str:
            return key

    for transport in (Synchronous(), object()):
        with pytest.raises(TypeError):
            library.Pipeline(transport)


@needs_mypy
def test_types(package: Installed, subject_path: Path) -> None:
    usage = """
from streamforge import Event, Pipeline, Transport

class Mine:
    async def fetch(self, key: str) -> str:
        return key

class Wrong:
    def fetch(self, key: str) -> str:
        return key

async def client() -> None:
    mine: Transport = Mine()
    events: list[Event] = await Pipeline(mine, workers=2).run(["a"], operation="x")
    Pipeline(Wrong())  # rejected
    Pipeline(mine, 2)  # rejected
    await Pipeline(mine).run([1])  # rejected
"""
    assert type_report(package, usage) == []
    assert source_errors(subject_path) == ""


def test_its_own_tests(package: Installed, subject_path: Path) -> None:
    folder = project(subject_path) / "tests"
    assert "Pipeline" in "".join(path.read_text("utf-8") for path in folder.glob("test_*.py"))
    assert failures(package, folder) == set()


@pytest.mark.keeps
@pytest.mark.parametrize("name", earlier("1.1"))
def test_earlier_clients(package: Installed, name: str) -> None:
    assert failures(package, suite(name)) == set()


def test_clients(package: Installed) -> None:
    assert failures(package, suite("1.1")) == set()
