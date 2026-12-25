"""Reference for asyncio-lifetimes/build.

Alternative for run_all: asyncio.gather plus cancellation and a second gather in "finally".
It also works, but TaskGroup already contains that logic.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Coroutine, Iterable
from types import TracebackType
from typing import Any, Self


async def _await[T](operation: Awaitable[T]) -> T:
    return await operation


async def run_all[T](operations: Iterable[Awaitable[T]]) -> list[T]:
    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(_await(operation)) for operation in operations]
    return [task.result() for task in tasks]


class SupervisorClosedError(Exception):
    """A task was started after its supervisor had ended."""


class Supervisor:
    """Own background tasks that may fail without stopping anything else."""

    def __init__(self) -> None:
        self.failures: list[tuple[str, BaseException]] = []
        self._tasks: set[asyncio.Task[Any]] = set()
        self._closed = False

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self._closed = True
        for task in self._tasks:
            task.cancel()
        # gather() waits for every task even if it is cancelled itself.
        await asyncio.gather(*self._tasks, return_exceptions=True)

    def start[T](self, operation: Coroutine[Any, Any, T], *, name: str) -> asyncio.Task[T]:
        if self._closed:
            operation.close()  # otherwise Python warns that it was never awaited
            raise SupervisorClosedError(name)
        task = asyncio.create_task(operation, name=name)
        self._tasks.add(task)
        task.add_done_callback(self._finished)
        return task

    def _finished(self, task: asyncio.Task[Any]) -> None:
        self._tasks.discard(task)
        if not task.cancelled() and (error := task.exception()) is not None:
            self.failures.append((task.get_name(), error))
