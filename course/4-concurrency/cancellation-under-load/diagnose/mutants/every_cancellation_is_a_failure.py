# rejected by: test_cancelling_ingest_is_passed_on
import asyncio
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol


class Transport(Protocol):
    async def fetch(self, record_id: int) -> str: ...


class PipelineError(Exception):
    """One or more fetches failed; __cause__ is the ExceptionGroup."""


class TransportCancelledError(Exception):
    """The transport raised CancelledError although nobody cancelled ingest()."""


@dataclass(frozen=True, slots=True)
class Record:
    record_id: int
    payload: str


async def ingest(
    transport: Transport, record_ids: Iterable[int], *, workers: int = 2, capacity: int = 2
) -> list[Record]:
    queue: asyncio.Queue[tuple[int, int] | None] = asyncio.Queue(maxsize=capacity)
    results: dict[int, Record] = {}

    async def fetch(record_id: int) -> str:
        try:
            return await transport.fetch(record_id)
        except asyncio.CancelledError as error:
            raise TransportCancelledError(f"record {record_id} was cancelled") from error

    async def produce() -> None:
        for index, record_id in enumerate(record_ids):
            await queue.put((index, record_id))
        for _ in range(workers):
            await queue.put(None)

    async def work() -> None:
        while (job := await queue.get()) is not None:
            index, record_id = job
            payload = await fetch(record_id)
            results[index] = Record(record_id, payload)

    try:
        async with asyncio.TaskGroup() as group:
            group.create_task(produce())
            for _ in range(workers):
                group.create_task(work())
    except (ExceptionGroup, asyncio.CancelledError) as error:
        raise PipelineError("import failed") from error
    return [results[index] for index in range(len(results))]
