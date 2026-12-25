# rejected by: test_delivers_100_000_jobs_within_the_bounds
# rejected by: test_uses_all_workers_and_reads_ahead
import asyncio
from collections.abc import AsyncIterable, Callable
from contextlib import aclosing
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
    limit = asyncio.Semaphore(in_flight)
    delivered = retries = 0

    async def deliver(job: Job) -> None:
        nonlocal delivered, retries
        async with limit:
            for attempt in range(1, attempts + 1):
                try:
                    async with asyncio.timeout(attempt_timeout):
                        await transport.send(job, key=f"job-{job.job_id}")
                    delivered += 1
                    return
                except asyncio.CancelledError as error:
                    task = asyncio.current_task()
                    if task is None or task.cancelling():
                        raise
                    raise DeliveryError(f"sending job {job.job_id} was cancelled") from error
                except (TimeoutError, TransientTransportError) as error:
                    if attempt == attempts:
                        raise DeliveryError(f"job {job.job_id} failed") from error
                retries += 1
                await asyncio.sleep(delay(attempt))

    async with aclosing(aiter(jobs)) as source, asyncio.TaskGroup() as group:
        async for job in source:
            group.create_task(deliver(job))
    return Summary(delivered, retries)
