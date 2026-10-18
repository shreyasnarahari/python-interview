import asyncio
from collections.abc import AsyncGenerator, Generator, Iterable
from dataclasses import replace
from typing import cast

import pytest

from streamforge import AsyncPipeline, Pipeline, Record, Result, TransformError
from streamforge.builtins import Strip, Uppercase


class Append:
    def __init__(self, name: str, suffix: str) -> None:
        self.name = name
        self.suffix = suffix

    def transform(self, record: Record) -> Record:
        return replace(record, text=f"{record.text}{self.suffix}")


class Explode:
    name = "explode"

    def transform(self, record: Record) -> Record:
        raise ValueError("boom")


async def async_records(records: Iterable[Record]) -> AsyncGenerator[Record, None]:
    for record in records:
        yield record


def other_tasks() -> set[asyncio.Task[object]]:
    return {
        task
        for task in asyncio.all_tasks()
        if task is not asyncio.current_task() and not task.done()
    }


async def test_sync_async_equivalence_and_deterministic_order() -> None:
    records = [Record("2", " two "), Record("1", " one ")]
    plugins = (Strip(), Append("first", "-one"), Append("second", "-two"), Uppercase())

    synchronous = Pipeline(plugins).collect(records)
    asynchronous = await AsyncPipeline(plugins).collect(async_records(records))

    expected = [Result("2", "TWO-ONE-TWO"), Result("1", "ONE-ONE-TWO")]
    assert synchronous == expected
    assert asynchronous == expected


async def test_empty_input() -> None:
    assert Pipeline([]).collect([]) == []
    assert await AsyncPipeline([]).collect(async_records([])) == []


def test_stream_is_lazy_and_closes_source_on_consumer_close() -> None:
    consumed: list[int] = []
    closed: list[bool] = []

    def source() -> Generator[Record, None, None]:
        try:
            for index, text in enumerate(("alpha", "beta", "gamma")):
                consumed.append(index)
                yield Record(str(index), text)
        finally:
            closed.append(True)

    stream = Pipeline([Uppercase()]).stream(source())
    assert consumed == []
    assert next(stream) == Result("0", "ALPHA")
    assert consumed == [0]
    stream.close()
    assert closed == [True]


def test_transform_failure_has_context_cause_and_cleanup() -> None:
    closed: list[bool] = []

    def source() -> Generator[Record, None, None]:
        try:
            yield Record("secret-key", "payload")
        finally:
            closed.append(True)

    with pytest.raises(TransformError) as captured:
        Pipeline([Explode()]).collect(source())

    error = captured.value
    assert error.plugin_name == "explode"
    assert error.stage == "transform"
    assert error.record_index == 0
    assert isinstance(error.__cause__, ValueError)
    assert str(error.__cause__) == "boom"
    assert "explode" in str(error)
    assert "payload" not in str(error)
    assert closed == [True]


def test_invalid_transform_return_is_chained() -> None:
    class InvalidReturn:
        name = "invalid-return"

        def transform(self, record: Record) -> Record:
            return cast(Record, record.text)

    with pytest.raises(TransformError) as captured:
        Pipeline([InvalidReturn()]).collect([Record("key", "text")])
    assert isinstance(captured.value.__cause__, TypeError)


async def test_cancellation_propagates_and_closes_source() -> None:
    waiting = asyncio.Event()
    release = asyncio.Event()
    closed = asyncio.Event()

    async def source() -> AsyncGenerator[Record, None]:
        try:
            yield Record("0", "zero")
            waiting.set()
            await release.wait()
            yield Record("1", "one")
        finally:
            closed.set()

    baseline = other_tasks()
    task = asyncio.create_task(AsyncPipeline([]).collect(source()))
    await waiting.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    assert closed.is_set()
    assert other_tasks() == baseline


async def test_async_transform_failure_closes_source() -> None:
    closed = asyncio.Event()

    async def source() -> AsyncGenerator[Record, None]:
        try:
            yield Record("0", "zero")
        finally:
            closed.set()

    with pytest.raises(TransformError) as captured:
        await AsyncPipeline([Explode()]).collect(source())
    assert isinstance(captured.value.__cause__, ValueError)
    assert closed.is_set()
