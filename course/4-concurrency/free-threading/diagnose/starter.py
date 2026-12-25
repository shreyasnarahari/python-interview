"""Symptom: since the service runs on a free-threaded build, every line of the audit log has the
same request ID. Before that, no line had one, and nobody noticed.

AuditLog writes entries in a background thread, so that requests do not wait for the disk. It
should:

- give each entry the request ID that was active where record() was called, or "-" if there was
  none. describe() runs in the background thread and reads request_id itself, like a library
  that you cannot change. So passing the ID along as an argument is not enough;
- behave the same on every build, whoever makes the first call;
- write all entries in one background thread, in the order of the calls, even if several threads
  make the first call at the same time;
- leave nothing behind: an entry without a request must not show the ID of an earlier one.

Print request_id.get() in describe() on a normal and on a free-threaded build before you change
anything. Then find out which context a new thread starts with, and when this thread starts.
"""

from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from contextvars import ContextVar

request_id: ContextVar[str] = ContextVar("request_id", default="-")


def describe(action: str) -> str:
    return f"{request_id.get()} {action}"


class AuditLog:
    def __init__(self, describe: Callable[[str], str] = describe) -> None:
        self.entries: list[str] = []
        self._describe = describe
        self._pool: ThreadPoolExecutor | None = None

    def record(self, action: str) -> Future[None]:
        if self._pool is None:
            self._pool = ThreadPoolExecutor(max_workers=1)
        return self._pool.submit(self._write, action)

    def _write(self, action: str) -> None:
        self.entries.append(self._describe(action))
