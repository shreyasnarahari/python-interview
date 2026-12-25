import asyncio
import gc
import random
import weakref
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import aclosing
from types import ModuleType
from typing import Any

import pytest

from tests.concurrency import within


class InjectedError(Exception):
    """Raised by a test; no submission can raise it by accident."""


async def turns(count: int) -> None:
    for _ in range(count):
        await asyncio.sleep(0)


class Source:
    """Give 0, 1, 2 and so on, then end or raise. The limit keeps a wrong solution finite."""

    def __init__(self, limit: int = 500, error: BaseException | None = None) -> None:
        self.limit, self.error = limit, error
        self.produced, self.closed = 0, False

    async def items(self) -> AsyncIterator[int]:
        try:
            while self.produced < self.limit:
                self.produced += 1
                yield self.produced - 1
            if self.error is not None:
                raise self.error
        finally:
            try:
                await turns(2)
            finally:
                self.closed = True


class Handler:
    """Count what runs. "work" decides what one call does."""

    def __init__(self, work: Callable[[int], Awaitable[Any]]) -> None:
        self.work = work
        self.running = self.most = self.started = self.ended = 0

    async def __call__(self, item: int) -> int:
        self.running += 1
        self.started += 1
        self.most = max(self.most, self.running)
        try:
            await self.work(item)
            return item * 10
        finally:
            try:
                await turns(12)  # a second cancellation may arrive here
            finally:
                self.running -= 1
                self.ended += 1


async def collect(
    subject: ModuleType,
    source: AsyncIterator[int],
    handle: Handler,
    results: list[int],
    *,
    workers: int = 2,
    window: int = 4,
) -> None:
    stream = subject.ordered_map(source, handle, workers=workers, window=window)
    async with asyncio.timeout(1), aclosing(stream):
        async for result in stream:
            results.append(result)


async def test_results_keep_the_order(subject: ModuleType) -> None:
    source, results = Source(20), list[int]()
    handle = Handler(lambda item: turns((item * 7) % 11))
    await collect(subject, source.items(), handle, results, workers=3, window=6)
    assert results == [item * 10 for item in range(20)]
    assert handle.most == 3
    assert source.closed and handle.running == 0


async def test_a_slow_item_cannot_fill_the_memory(subject: ModuleType) -> None:
    release, source, results = asyncio.Event(), Source(), list[int]()

    async def first_is_slow(item: int) -> None:
        if item == 0:
            await release.wait()

    task = asyncio.create_task(
        collect(subject, source.items(), Handler(first_is_slow), results, window=5)
    )
    await turns(100)
    assert results == []
    assert source.produced == 5, "read exactly the window, no more and no less"
    release.set()
    await task
    assert results == [item * 10 for item in range(source.limit)]


async def test_results_do_not_stay_in_memory(subject: ModuleType) -> None:
    class Page:
        pass

    seen: list[weakref.ref[Page]] = []

    async def load(item: int) -> Page:
        await turns(1)
        page = Page()
        seen.append(weakref.ref(page))
        return page

    stream = subject.ordered_map(Source(60).items(), load, workers=2, window=4)
    async with asyncio.timeout(1), aclosing(stream):
        for _ in range(50):
            await anext(stream)
        gc.collect()
        alive = sum(reference() is not None for reference in seen)
        assert alive <= 6, f"{alive} results that were handed out are still in memory"


async def test_a_slow_caller_holds_back_the_source(subject: ModuleType) -> None:
    source, received = Source(50), 0
    stream = subject.ordered_map(source.items(), Handler(lambda _: turns(1)), workers=2, window=4)
    async with asyncio.timeout(1), aclosing(stream):
        async for _ in stream:
            received += 1
            await turns(20)
            assert source.produced - received <= 4
    assert received == 50


async def test_a_ready_result_does_not_wait_for_the_source(subject: ModuleType) -> None:
    async def one_then_silence() -> AsyncIterator[int]:
        yield 1
        await asyncio.sleep(60)

    handle = Handler(lambda _: turns(1))
    stream = subject.ordered_map(one_then_silence(), handle, workers=1, window=4)
    async with asyncio.timeout(1), aclosing(stream):
        assert await anext(stream) == 10


async def test_handler_error_arrives_in_its_place(subject: ModuleType) -> None:
    async def third_fails(item: int) -> None:
        if item == 2:
            raise InjectedError
        await turns(10)

    source, handle, results = Source(), Handler(third_fails), list[int]()
    with pytest.raises(InjectedError):
        await collect(subject, source.items(), handle, results, workers=3, window=6)
    assert results == [0, 10]
    assert source.closed and handle.running == 0


async def test_source_error_comes_after_the_results(subject: ModuleType) -> None:
    source, handle, results = Source(3, InjectedError()), Handler(lambda _: turns(9)), list[int]()
    with pytest.raises(InjectedError):
        await collect(subject, source.items(), handle, results)
    assert results == [0, 10, 20]
    assert source.closed and handle.running == 0


@pytest.mark.parametrize("culprit", ["source", "handler"])
async def test_unexpected_cancellation_is_a_failure(subject: ModuleType, culprit: str) -> None:
    async def maybe_cancelled(item: int) -> None:
        if culprit == "handler" and item == 1:
            raise asyncio.CancelledError
        await turns(1)

    source = Source(2, asyncio.CancelledError() if culprit == "source" else None)
    results: list[int] = []
    with pytest.raises(subject.UnexpectedCancellationError):
        await collect(subject, source.items(), Handler(maybe_cancelled), results)
    assert results == ([0, 10] if culprit == "source" else [0])


async def test_cancelling_at_any_turn_leaves_nothing_behind(subject: ModuleType) -> None:
    for turn in range(1, 60):
        source, handle, results = Source(), Handler(lambda item: turns(item % 5)), list[int]()
        task = asyncio.create_task(
            collect(subject, source.items(), handle, results, workers=3, window=5)
        )
        await turns(turn)
        assert not task.done()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await within(1, task)
        assert handle.running == 0, f"a handler still runs after cancelling at turn {turn}"
        assert source.closed or source.produced == 0, f"source left open at turn {turn}"


async def test_closing_early_leaves_nothing_behind(subject: ModuleType) -> None:
    source, handle = Source(), Handler(lambda _: turns(3))
    stream = subject.ordered_map(source.items(), handle, workers=3, window=5)
    async with asyncio.timeout(1), aclosing(stream):
        async for result in stream:
            if result == 30:
                break
    assert handle.running == 0
    assert source.closed


async def test_nothing_is_lost_under_random_load(subject: ModuleType) -> None:
    for seed in range(60):
        chance = random.Random(seed)
        workers = chance.randint(1, 5)
        window = workers + chance.randint(0, 6)
        size, fails_at = chance.randint(0, 40), chance.choice([99, chance.randint(0, 40)])
        pauses = [chance.randint(0, 6) for _ in range(41)]

        async def work(item: int, fails_at: int = fails_at, pauses: Any = pauses) -> None:
            await turns(pauses[item])
            if item == fails_at:
                raise InjectedError

        source, handle, results = Source(size), Handler(work), list[int]()
        failed = fails_at < size
        try:
            await collect(subject, source.items(), handle, results, workers=workers, window=window)
            assert not failed
        except InjectedError:
            assert failed
        assert results == [item * 10 for item in range(min(fails_at, size))], seed
        assert handle.most <= workers, seed
        assert handle.running == 0 and handle.started == handle.ended <= source.produced, seed
        assert source.closed, seed


@pytest.mark.parametrize(("workers", "window"), [(0, 4), (3, 2)])
async def test_invalid_limits(subject: ModuleType, workers: int, window: int) -> None:
    source, handle = Source(1), Handler(lambda _: turns(1))
    with pytest.raises(ValueError):
        await collect(subject, source.items(), handle, [], workers=workers, window=window)
