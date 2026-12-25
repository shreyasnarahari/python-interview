"""Reference for free-threading/diagnose.

Cause: nobody passed the context to the background thread. What the thread sees then depends on
the build. On a normal build, a new thread starts with an empty context, so every entry gets the
default. On a free-threaded build it starts with a copy of its creator's context. The pool starts
its thread during the first record(), inside the first request, and keeps that thread.

Repair: copy the context at the moment of the call, and run the work in that copy. The copy also
throws away whatever the work sets.

Creating the pool in __init__ removes the second bug, the check-then-act on self._pool. The
thread itself still starts with the first submit(), but its own context no longer matters.
"""

from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from contextvars import ContextVar, copy_context

request_id: ContextVar[str] = ContextVar("request_id", default="-")


def describe(action: str) -> str:
    return f"{request_id.get()} {action}"


class AuditLog:
    def __init__(self, describe: Callable[[str], str] = describe) -> None:
        self.entries: list[str] = []
        self._describe = describe
        self._pool = ThreadPoolExecutor(max_workers=1)

    def record(self, action: str) -> Future[None]:
        return self._pool.submit(copy_context().run, self._write, action)

    def _write(self, action: str) -> None:
        self.entries.append(self._describe(action))
