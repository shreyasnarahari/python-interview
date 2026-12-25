"""An outbox that delivers mails in a background thread.

Reference for testing-and-debugging/diagnose. The hang: deliver() raised, so the thread ended with
the error and never called task_done(). close() waited in Queue.join() for a count that nobody
would ever finish. In the stacks, the main thread is in join(), and the worker is not there at all.

Each mail now ends in task_done(), whatever happens to it, and an error of deliver() becomes an
entry in failures. close() sends an end marker and waits for the thread, which has nothing left
that could stop it early.
"""

import random
import threading
from collections.abc import Callable
from queue import Queue


def check_address(address: str) -> None:
    name, _, domain = address.partition("@")
    if not name or not domain or "@" in domain:
        raise ValueError(f"not an address: {address!r}")


def retry_delay(attempt: int) -> float:
    return float(2**attempt * random.uniform(1, 1.5))


class Outbox:
    def __init__(self, deliver: Callable[[str, str], None]) -> None:
        self.failures: list[str] = []
        self._deliver = deliver
        self._queue: Queue[tuple[str, str] | None] = Queue()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def send(self, address: str, text: str) -> None:
        check_address(address)
        self._queue.put((address, text))

    def close(self) -> None:
        self._queue.put(None)
        self._thread.join()

    def _run(self) -> None:
        while (mail := self._queue.get()) is not None:
            address, text = mail
            try:
                self._deliver(address, text)
            except Exception:
                self.failures.append(address)
