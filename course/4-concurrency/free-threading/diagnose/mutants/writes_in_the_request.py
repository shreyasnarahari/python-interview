# rejected by: test_one_background_thread_for_all
from collections.abc import Callable
from concurrent.futures import Future
from contextvars import ContextVar

request_id: ContextVar[str] = ContextVar("request_id", default="-")


def describe(action: str) -> str:
    return f"{request_id.get()} {action}"


class AuditLog:
    def __init__(self, describe: Callable[[str], str] = describe) -> None:
        self.entries: list[str] = []
        self._describe = describe

    def record(self, action: str) -> Future[None]:
        done: Future[None] = Future()
        self._write(action)
        done.set_result(None)
        return done

    def _write(self, action: str) -> None:
        self.entries.append(self._describe(action))
