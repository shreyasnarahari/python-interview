import asyncio
import random
from collections import Counter, defaultdict
from collections.abc import AsyncIterator, Awaitable, Callable
from types import ModuleType
from typing import Any

import pytest

from tests.concurrency import within


class InjectedError(Exception):
    """Raised by a test; no submission can raise it by accident."""


async def turns(count: int) -> None:
    for _ in range(count):
        await asyncio.sleep(0)


class World:
    """A source of jobs, and a handler that notes what happens at the same time."""

    def __init__(
        self,
        subject: ModuleType,
        customers: str,
        work: Callable[[Any], Awaitable[None]] | None = None,
        error: Exception | None = None,
    ) -> None:
        self.jobs = [subject.Job(name, number) for number, name in enumerate(customers)]
        self.work, self.error = work, error
        self.read = self.finished = self.most = self.ahead = 0
        self.running: Counter[str] = Counter()
        self.order: defaultdict[str, list[int]] = defaultdict(list)

    async def source(self) -> AsyncIterator[Any]:
        for job in self.jobs:
            self.read += 1
            self.ahead = max(self.ahead, self.read - self.finished)
            yield job
        if self.error is not None:
            raise self.error

    async def handle(self, job: Any) -> None:
        assert self.running[job.customer] == 0, "two jobs of one customer at the same time"
        self.running[job.customer] += 1
        self.most = max(self.most, self.running.total())
        self.order[job.customer].append(job.number)
        try:
            if self.work is not None:
                await self.work(job)
        finally:
            try:
                await turns(2)
            finally:
                self.running[job.customer] -= 1
                self.finished += 1


async def test_in_order_for_each_customer(subject: ModuleType) -> None:
    async def work(job: Any) -> None:
        await turns(job.number * 7 % 5)

    world = World(subject, "abacabdabc", work)
    report = await within(2, subject.ingest(world.source(), world.handle, limit=3))
    assert sorted(report.handled) == list(range(10))
    assert (report.failed, report.skipped) == ([], [])
    assert world.order == {"a": [0, 2, 4, 7], "b": [1, 5, 8], "c": [3, 9], "d": [6]}


async def test_a_slow_customer_holds_back_nobody(subject: ModuleType) -> None:
    gate = asyncio.Event()

    async def work(job: Any) -> None:
        if job.customer == "a":
            await gate.wait()

    world = World(subject, "aaab" + "bcd" * 4, work)
    task = asyncio.create_task(subject.ingest(world.source(), world.handle, limit=2))
    await turns(300)
    assert world.order == {
        "a": [0],
        "b": [3, 4, 7, 10, 13],
        "c": [5, 8, 11, 14],
        "d": [6, 9, 12, 15],
    }
    gate.set()
    assert len((await within(2, task)).handled) == 16


async def test_the_limits(subject: ModuleType) -> None:
    async def work(job: Any) -> None:
        await turns(3)

    many = "".join(chr(ord("a") + number % 20) for number in range(200))
    world = World(subject, many, work)
    await within(3, subject.ingest(world.source(), world.handle, limit=4, window=10))
    assert (world.most, world.finished) == (4, 200)
    assert world.ahead <= 10
    world = World(subject, many, work)
    await within(3, subject.ingest(world.source(), world.handle, limit=9, window=5))
    assert world.most == 5


async def test_a_failure_skips_the_rest_of_the_customer(subject: ModuleType) -> None:
    async def work(job: Any) -> None:
        if job.number in (2, 5):
            raise InjectedError

    world = World(subject, "abaabbab", work)
    report = await within(2, subject.ingest(world.source(), world.handle))
    assert (sorted(report.handled), sorted(report.failed)) == ([0, 1, 4], [2, 5])
    assert sorted(report.skipped) == [3, 6, 7]
    assert world.order == {"a": [0, 2], "b": [1, 4, 5]}


async def test_an_error_of_the_source(subject: ModuleType) -> None:
    async def work(job: Any) -> None:
        await asyncio.sleep(60)

    world = World(subject, "abc", work, InjectedError())
    with pytest.raises(InjectedError):
        await within(2, subject.ingest(world.source(), world.handle))
    assert world.running.total() == 0


async def test_cancelling_at_any_turn(subject: ModuleType) -> None:
    before = {task for task in asyncio.all_tasks() if task is not asyncio.current_task()}

    async def work(job: Any) -> None:
        await turns(job.number % 4)
        if job.number % 9 == 8:
            raise InjectedError

    for turn in range(1, 60):
        world = World(subject, "abcab" * 200, work)
        task = asyncio.create_task(subject.ingest(world.source(), world.handle, limit=2, window=4))
        await turns(turn)
        assert not task.done()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await within(1, task)
        assert world.running.total() == 0, f"a job still runs after cancelling at turn {turn}"
        left = {other for other in asyncio.all_tasks() if other is not asyncio.current_task()}
        assert left == before, f"a task is left after cancelling at turn {turn}"


async def test_nothing_is_lost_under_random_load(subject: ModuleType) -> None:
    for seed in range(40):
        chance = random.Random(seed)
        customers = "".join(chance.choices("abcdef", k=chance.randint(0, 60)))
        pauses = [chance.randint(0, 5) for _ in customers]
        wrong = {number for number in range(len(customers)) if chance.random() < 0.05}

        async def work(job: Any, pauses: Any = pauses, wrong: Any = wrong) -> None:
            await turns(pauses[job.number])
            if job.number in wrong:
                raise InjectedError

        limit, window = chance.randint(1, 5), chance.randint(1, 12)
        world = World(subject, customers, work)
        report = await within(
            3, subject.ingest(world.source(), world.handle, limit=limit, window=window)
        )
        everything = [*report.handled, *report.failed, *report.skipped]
        assert sorted(everything) == list(range(len(customers))), seed
        assert all(numbers == sorted(numbers) for numbers in world.order.values()), seed
        assert set(report.failed) <= wrong and not set(report.handled) & wrong, seed
        assert world.most <= limit, seed


@pytest.mark.parametrize(("limit", "window"), [(0, 5), (5, 0)])
async def test_impossible_limits(subject: ModuleType, limit: int, window: int) -> None:
    world = World(subject, "a")
    with pytest.raises(ValueError):
        await subject.ingest(world.source(), world.handle, limit=limit, window=window)
