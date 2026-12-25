# rejected by: test_each_entry_has_the_id_of_its_request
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
        self._context = copy_context()

    def record(self, action: str) -> Future[None]:
        return self._pool.submit(self._context.run, self._write, action)

    def _write(self, action: str) -> None:
        self.entries.append(self._describe(action))
