"""Reference for cancellation-under-load/gate.

A fixed set of workers limits the sends, and a bounded queue limits the reading. The TaskGroup
cancels and awaits everything, so there is no cleanup code of our own except closing the source.
End markers are sent only after a normal end: after a failure nobody would take them out of the
queue. From 3.13, queue.shutdown() does the same job without markers.

On duplicates: the key comes from the job, not from the attempt. The promise is "at least once,
and the service ignores repeats". Once the service forgets a key, a late repeat is done again.
A client alone cannot promise exactly once, because it cannot tell a lost request from a lost
answer.
"""

import asyncio
from collections.abc import AsyncIterable, Callable
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class Job:
    job_id: int
    payload: str


@dataclass(frozen=True, slots=True)
class Summary:
    delivered: int
    retries: int


class TransientTransportError(Exception):
    """The send failed, but may succeed when it is repeated."""


class DeliveryError(Exception):
    """A job could not be delivered."""


class Transport(Protocol):
    async def send(self, job: Job, *, key: str) -> None:
        """Deliver a job. The service ignores a key that it has already seen."""


async def ingest(
    jobs: AsyncIterable[Job],
    transport: Transport,
    *,
    in_flight: int = 32,
    capacity: int = 128,
    attempts: int = 3,
    attempt_timeout: float = 0.25,
    delay: Callable[[int], float],
) -> Summary:
    queue: asyncio.Queue[Job | None] = asyncio.Queue(maxsize=capacity)
    delivered = retries = 0

    async def read() -> None:
        iterator = aiter(jobs)
        try:
            async for job in iterator:
                await queue.put(job)
        finally:
            aclose = getattr(iterator, "aclose", None)
            if aclose is not None:
                await aclose()
        for _ in range(in_flight):
            await queue.put(None)

    async def send_once(job: Job) -> None:
        try:
            async with asyncio.timeout(attempt_timeout):
                await transport.send(job, key=f"job-{job.job_id}")
        except asyncio.CancelledError as error:
            task = asyncio.current_task()
            if task is None or task.cancelling():
                raise
            raise DeliveryError(f"sending job {job.job_id} was cancelled") from error

    async def deliver(job: Job) -> None:
        nonlocal retries
        for attempt in range(1, attempts + 1):
            try:
                return await send_once(job)
            except (TimeoutError, TransientTransportError) as error:
                if attempt == attempts:
                    message = f"job {job.job_id} failed {attempts} times"
                    raise DeliveryError(message) from error
            retries += 1
            await asyncio.sleep(delay(attempt))

    async def work() -> None:
        nonlocal delivered
        while (job := await queue.get()) is not None:
            await deliver(job)
            delivered += 1

    async with asyncio.TaskGroup() as group:
        group.create_task(read())
        for _ in range(in_flight):
            group.create_task(work())
    return Summary(delivered, retries)
