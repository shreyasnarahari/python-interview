import asyncio
import logging
from collections.abc import Iterable
from dataclasses import dataclass

from resilient_pipeline.context import operation_id
from resilient_pipeline.models import Record, Transport


class TransientError(Exception):
    """A failure that may succeed when retried."""


class PipelineError(Exception):
    """One or more pipeline children failed; __cause__ is the ExceptionGroup."""


@dataclass(frozen=True, slots=True)
class _Work:
    index: int
    record_id: int


@dataclass(frozen=True, slots=True)
class _Stop:
    pass


class Pipeline:
    def __init__(
        self,
        transport: Transport,
        *,
        workers: int = 2,
        capacity: int = 2,
        attempts: int = 3,
        timeout: float = 1.0,
        retry_delay: float = 0.1,
        logger: logging.Logger | None = None,
    ) -> None:
        if min(workers, capacity, attempts) < 1 or timeout <= 0 or retry_delay < 0:
            raise ValueError("workers, capacity, attempts, and delays must be valid")
        self.transport = transport
        self.workers = workers
        self.capacity = capacity
        self.attempts = attempts
        self.timeout = timeout
        self.retry_delay = retry_delay
        self.logger = logger or logging.getLogger(__name__)
        self._full = asyncio.Event()
        self._retrying = asyncio.Event()

    async def wait_until_full(self) -> None:
        await self._full.wait()

    async def wait_for_retry(self) -> None:
        await self._retrying.wait()

    async def run(self, record_ids: Iterable[int], *, operation: str = "ingest") -> list[Record]:
        token = operation_id.set(operation)
        try:
            return await self._run(record_ids)
        finally:
            operation_id.reset(token)

    async def _run(self, record_ids: Iterable[int]) -> list[Record]:
        queue: asyncio.Queue[_Work | _Stop] = asyncio.Queue(maxsize=self.capacity)
        results: dict[int, Record] = {}

        async def produce() -> None:
            for index, record_id in enumerate(record_ids):
                await queue.put(_Work(index, record_id))
                if queue.full():
                    self._full.set()
            for _ in range(self.workers):
                await queue.put(_Stop())

        async def work() -> None:
            while True:
                message = await queue.get()
                self._full.clear()
                try:
                    if isinstance(message, _Stop):
                        return
                    payload = await self._fetch_payload(message.record_id)
                    results[message.index] = Record(message.record_id, payload)
                finally:
                    queue.task_done()

        try:
            async with asyncio.TaskGroup() as group:
                group.create_task(produce())
                for _ in range(self.workers):
                    group.create_task(work())
        except ExceptionGroup as error:
            raise PipelineError("ingestion pipeline failed") from error
        return [results[index] for index in range(len(results))]

    async def _fetch_payload(self, record_id: int) -> str:
        for attempt in range(1, self.attempts + 1):
            try:
                async with asyncio.timeout(self.timeout):
                    payload = await self.transport.fetch(record_id)
                self.logger.info(
                    "record complete operation=%s record_id=%d attempt=%d",
                    operation_id.get(),
                    record_id,
                    attempt,
                )
                return payload
            except (TimeoutError, TransientError) as error:
                if attempt == self.attempts:
                    raise TransientError(f"record {record_id} exhausted retries") from error
                self.logger.warning(
                    "record retry operation=%s record_id=%d attempt=%d error=%s",
                    operation_id.get(),
                    record_id,
                    attempt,
                    type(error).__name__,
                )
                self._retrying.set()
                await asyncio.sleep(self.retry_delay)
        raise AssertionError("validated attempt count must reach a return or exception")
