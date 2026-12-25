"""Fetch events by key, several at a time.

One task takes the keys and puts them into a bounded queue; a fixed number of workers empties it.
All of them live in a TaskGroup, so when run() has ended, for whatever reason, none is left.
"""

import asyncio
import logging
from collections.abc import Iterable
from typing import Protocol

from streamforge.events import Event, parse_event

_logger = logging.getLogger("streamforge")


class Transport(Protocol):
    async def fetch(self, key: str) -> str:
        """Return the event for a key as a line of JSON."""


class TransientError(Exception):
    """Raised by a transport if another attempt may succeed."""


class FetchError(Exception):
    """One key has failed for good. The cause is the last error."""

    def __init__(self, key: str, attempts: int, error: BaseException) -> None:
        super().__init__(f"key {key!r}, attempt {attempts}: {type(error).__name__}")
        self.key = key
        self.attempts = attempts


class PipelineError(Exception):
    """A run has failed. The cause is the ExceptionGroup with all errors."""


class Pipeline:
    def __init__(
        self,
        transport: Transport,
        *,
        workers: int = 4,
        capacity: int = 8,
        attempts: int = 3,
        timeout: float = 1.0,
        retry_delay: float = 0.1,
    ) -> None:
        if min(workers, capacity, attempts) < 1:
            raise ValueError("workers, capacity and attempts must be at least 1")
        if timeout <= 0 or retry_delay < 0:
            raise ValueError("timeout must be positive, and retry_delay not negative")
        if not asyncio.iscoroutinefunction(getattr(transport, "fetch", None)):
            raise TypeError("a transport needs a method 'async def fetch(self, key)'")
        self._transport = transport
        self._workers = workers
        self._capacity = capacity
        self._attempts = attempts
        self._timeout = timeout
        self._retry_delay = retry_delay

    async def run(self, keys: Iterable[str], *, operation: str = "ingest") -> list[Event]:
        # None tells a worker that there is nothing more to do.
        queue: asyncio.Queue[tuple[int, str] | None] = asyncio.Queue(self._capacity)
        events: dict[int, Event] = {}

        async def take_keys() -> None:
            for item in enumerate(keys):
                await queue.put(item)
            for _ in range(self._workers):
                await queue.put(None)

        async def work() -> None:
            while (item := await queue.get()) is not None:
                position, key = item
                events[position] = await self._fetch(key, operation)

        try:
            async with asyncio.TaskGroup() as group:
                group.create_task(take_keys())
                for _ in range(self._workers):
                    group.create_task(work())
        except ExceptionGroup as errors:
            raise PipelineError(f"{operation} failed: {errors.exceptions[0]}") from errors
        return [events[position] for position in range(len(events))]

    async def _fetch(self, key: str, operation: str) -> Event:
        try:
            async with asyncio.timeout(self._timeout):
                return await self._try(key, operation)
        except TimeoutError as error:
            raise FetchError(key, self._attempts, error) from error

    async def _try(self, key: str, operation: str) -> Event:
        for attempt in range(1, self._attempts + 1):
            try:
                line = await self._transport.fetch(key)
                return parse_event(line)
            except (TransientError, TimeoutError) as error:
                if attempt == self._attempts:
                    raise FetchError(key, attempt, error) from error
                _logger.warning(
                    "operation=%s key=%s attempt=%d failed: %s",
                    operation,
                    key,
                    attempt,
                    type(error).__name__,
                )
            except asyncio.CancelledError as error:
                # A TaskGroup takes a task that ends with CancelledError for one that was meant to
                # end. If nobody has asked for it, the event would be lost without a word.
                task = asyncio.current_task()
                if task is None or task.cancelling():
                    raise
                raise FetchError(key, attempt, error) from error
            except Exception as error:
                raise FetchError(key, attempt, error) from error
            await asyncio.sleep(self._retry_delay)
        raise AssertionError("the last attempt returns or raises")
