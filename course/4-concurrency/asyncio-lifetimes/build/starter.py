"""Two tools that own the tasks they start."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Coroutine, Iterable
from types import TracebackType
from typing import Any, Self


async def run_all[T](operations: Iterable[Awaitable[T]]) -> list[T]:
    """Run all operations at the same time and return their results in input order.

    - If one fails, the others are cancelled and have finished their cleanup before this
      function raises the failure in an ExceptionGroup.
    - No operations give an empty list.
    """
    raise NotImplementedError


class SupervisorClosedError(Exception):
    """A task was started after its supervisor had ended."""


class Supervisor:
    """Own background tasks that may fail without stopping anything else.

    async with Supervisor() as supervisor:
        supervisor.start(refresh_cache(), name="refresh")

    - start() returns at once. The caller may ignore the returned task: the supervisor keeps
      it alive until it ends.
    - A failing task disturbs neither the other tasks nor the block. As soon as it has ended,
      failures contains (task name, error). asyncio has nothing left to complain about, so it
      never logs "Task exception was never retrieved".
    - A cancelled task is not a failure.
    - Leaving the block cancels the tasks that still run and waits until their cleanup is
      done. This also holds when the block raises or is cancelled, and that error still
      reaches the caller.
    - After the block, start() raises SupervisorClosedError.
    """

    def __init__(self) -> None:
        self.failures: list[tuple[str, BaseException]] = []

    async def __aenter__(self) -> Self:
        raise NotImplementedError

    async def __aexit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        raise NotImplementedError

    def start[T](self, operation: Coroutine[Any, Any, T], *, name: str) -> asyncio.Task[T]:
        raise NotImplementedError
