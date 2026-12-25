# rejected by: test_what_a_library_sets_does_not_stay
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
        self._pool = ThreadPoolExecutor(max_workers=1)

    def record(self, action: str) -> Future[None]:
        request = request_id.get()
        return self._pool.submit(self._write, request, action)

    def _write(self, request: str, action: str) -> None:
        if request != "-":
            request_id.set(request)
        self.entries.append(self._describe(action))
