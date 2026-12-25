import asyncio
from types import ModuleType

import pytest

from tests.concurrency import within


class InjectedError(Exception):
    """Raised by a test; no submission can raise it by accident."""


async def turns(count: int) -> None:
    for _ in range(count):
        await asyncio.sleep(0)


class Transport:
    """Record 13 fails, 99 is cancelled by the transport itself, and 60 takes forever."""

    def __init__(self) -> None:
        self.running = 0

    async def fetch(self, record_id: int) -> str:
        self.running += 1
        try:
            await turns(record_id % 5)
            if record_id == 13:
                raise InjectedError
            if record_id == 99:
                raise asyncio.CancelledError
            if record_id == 60:
                await asyncio.sleep(60)
            return f"payload {record_id}"
        finally:
            self.running -= 1


@pytest.mark.keeps
@pytest.mark.parametrize("workers", [1, 3])
async def test_records_keep_the_order(subject: ModuleType, workers: int) -> None:
    ids = [4, 2, 3, 1, 5, 2]
    records = await within(2, subject.ingest(Transport(), iter(ids), workers=workers))
    assert records == [subject.Record(number, f"payload {number}") for number in ids]


@pytest.mark.keeps
async def test_failure_is_reported(subject: ModuleType) -> None:
    transport = Transport()
    with pytest.raises(subject.PipelineError) as caught:
        await within(2, subject.ingest(transport, [60, 13, 1]))
    assert isinstance(caught.value.__cause__, ExceptionGroup)
    assert [type(error) for error in caught.value.__cause__.exceptions] == [InjectedError]
    assert transport.running == 0


@pytest.mark.parametrize("workers", [1, 2, 4])
@pytest.mark.parametrize("ids", [[1, 99], [99, 1, 2, 3, 4, 5, 6, 7, 8]], ids=["last", "first"])
async def test_cancelled_fetch_is_a_failure(
    subject: ModuleType, workers: int, ids: list[int]
) -> None:
    transport = Transport()
    with pytest.raises(subject.PipelineError) as caught:
        await within(1, subject.ingest(transport, ids, workers=workers))
    assert isinstance(caught.value.__cause__, ExceptionGroup)
    causes = [type(error) for error in caught.value.__cause__.exceptions]
    assert causes == [subject.TransportCancelledError]
    assert transport.running == 0


@pytest.mark.keeps
async def test_cancelling_ingest_is_passed_on(subject: ModuleType) -> None:
    for turn in range(1, 25):
        transport = Transport()
        task = asyncio.create_task(subject.ingest(transport, [1, 60, 2, 60, 3, 60, 4]))
        await turns(turn)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await within(1, task)
        assert transport.running == 0, f"a fetch still runs after cancelling at turn {turn}"
