# rejected by: test_cancelled_fetch_is_a_failure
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
        return await transport.fetch(record_id)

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
    except ExceptionGroup as error:
        raise PipelineError("import failed") from error
    ordered = [results[index] for index in sorted(results)]
    if len(ordered) != (max(results) + 1 if results else 0):
        group_error = ExceptionGroup("missing", [TransportCancelledError("a record is missing")])
        raise PipelineError("import failed") from group_error
    return ordered
