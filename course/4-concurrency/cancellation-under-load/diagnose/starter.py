"""Symptom: the nightly import sometimes reports success, but has fewer records than IDs. Once it
did not end at all.

ingest() fetches records with a few workers. It should:

- return one record per ID, in the order of the IDs;
- raise PipelineError if a fetch fails. Its __cause__ is the ExceptionGroup with the failures;
- treat a fetch that raises CancelledError, although nobody cancelled ingest(), as such a
  failure: a TransportCancelledError in the group. Never lose the record and never hang;
- pass on the cancellation if ingest() itself is cancelled. Then no fetch may still run.

The transport is a connection pool. When it closes a broken connection, it cancels the futures
that wait for it. Reproduce the symptom with a small fake transport first: once with several
workers, once with a single one. Then write down who sees the CancelledError, and what a
TaskGroup does with a child that ends that way.
"""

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

    async def produce() -> None:
        for index, record_id in enumerate(record_ids):
            await queue.put((index, record_id))
        for _ in range(workers):
            await queue.put(None)

    async def work() -> None:
        while (job := await queue.get()) is not None:
            index, record_id = job
            payload = await transport.fetch(record_id)
            results[index] = Record(record_id, payload)

    try:
        async with asyncio.TaskGroup() as group:
            group.create_task(produce())
            for _ in range(workers):
                group.create_task(work())
    except ExceptionGroup as error:
        raise PipelineError("import failed") from error
    return [results[index] for index in sorted(results)]
