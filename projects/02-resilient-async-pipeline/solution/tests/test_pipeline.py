import asyncio
import logging
from collections.abc import Iterator

import pytest

from resilient_pipeline.models import Record
from resilient_pipeline.pipeline import Pipeline, PipelineError
from resilient_pipeline.testing import FakeTransport


def other_tasks() -> set[asyncio.Task[object]]:
    return {
        task
        for task in asyncio.all_tasks()
        if task is not asyncio.current_task() and not task.done()
    }


async def test_retry_and_input_order() -> None:
    transport = FakeTransport({1: "one", 2: "two"}, transient_failures={1: 1})
    pipeline = Pipeline(transport, retry_delay=0)
    assert await pipeline.run([2, 1]) == [Record(2, "two"), Record(1, "one")]
    assert transport.calls[1] == 2


async def test_bounded_queue_applies_backpressure() -> None:
    gate = asyncio.Event()
    transport = FakeTransport(
        {1: "one", 2: "two", 3: "three"},
        gates={1: gate, 2: gate, 3: gate},
    )
    pipeline = Pipeline(transport, workers=1, capacity=1)
    task = asyncio.create_task(pipeline.run([1, 2, 3]))
    await transport.called.wait()
    await pipeline.wait_until_full()
    assert transport.calls[1] == 1
    assert transport.calls[2] == 0
    assert not task.done()
    gate.set()
    assert [record.payload for record in await task] == ["one", "two", "three"]


async def test_producer_failure_cleans_up_tasks() -> None:
    def record_ids() -> Iterator[int]:
        yield 1
        raise RuntimeError("source failed")

    baseline = other_tasks()
    pipeline = Pipeline(FakeTransport({1: "one"}), retry_delay=0)
    with pytest.raises(PipelineError) as captured:
        await pipeline.run(record_ids())
    assert isinstance(captured.value.__cause__, ExceptionGroup)
    assert other_tasks() == baseline


async def test_timeout_exhausts_attempts() -> None:
    gate = asyncio.Event()
    transport = FakeTransport({1: "one"}, gates={1: gate})
    pipeline = Pipeline(transport, attempts=1, timeout=0.01)
    with pytest.raises(PipelineError):
        await pipeline.run([1])
    gate.set()


async def test_cancellation_during_retry_cleans_up() -> None:
    transport = FakeTransport({1: "one"}, transient_failures={1: 5})
    pipeline = Pipeline(transport, attempts=5, retry_delay=60)
    baseline = other_tasks()
    task = asyncio.create_task(pipeline.run([1]))
    await pipeline.wait_for_retry()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert other_tasks() == baseline


async def test_contextual_logging(caplog: pytest.LogCaptureFixture) -> None:
    transport = FakeTransport({7: "sensitive-payload"})
    pipeline = Pipeline(transport)
    with caplog.at_level(logging.INFO):
        await pipeline.run([7], operation="request-42")
    assert "operation=request-42" in caplog.text
    assert "record_id=7" in caplog.text
    assert "sensitive-payload" not in caplog.text
