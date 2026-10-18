import asyncio
from collections.abc import AsyncIterator
from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("starter.py"))


async def test_collect_and_failure() -> None:
    async def values() -> AsyncIterator[int]:
        yield 1
        yield 2

    assert await starter.bounded_collect(values(), 1) == [1, 2]

    async def broken() -> AsyncIterator[int]:
        yield 1
        raise ValueError("source failed")

    with pytest.raises(ValueError, match="source failed"):
        await starter.bounded_collect(broken(), 1)


async def test_consumer_cancellation_stops_source() -> None:
    started = asyncio.Event()
    stopped = asyncio.Event()

    async def source() -> AsyncIterator[int]:
        yield 1
        try:
            started.set()
            await asyncio.sleep(60)
            yield 2
        except asyncio.CancelledError:
            stopped.set()
            raise

    task = asyncio.create_task(starter.bounded_collect(source(), 1))
    await started.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert stopped.is_set()
