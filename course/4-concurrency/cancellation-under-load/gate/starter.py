"""Gate: bounded ingestion with retries. brief.md states what must hold."""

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
    raise NotImplementedError
