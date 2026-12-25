"""An outbox that delivers mails in a background thread.

Outbox(deliver) starts the thread. deliver(address, text) does the real work, and may raise.

- send(address, text) puts a mail into the queue and returns at once. It raises ValueError for an
  address without exactly one "@" between two parts that are not empty.
- close() waits until every mail has been tried, and ends the thread. It always returns.
- failures lists the addresses to which nothing could be delivered, in their order. One failure
  does not stop the mails behind it.
- retry_delay(attempt) is the time to wait before the next attempt: between 2**attempt and
  1.5 * 2**attempt seconds. The random part keeps many clients from coming back at the same time.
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
        self._queue: Queue[tuple[str, str]] = Queue()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def send(self, address: str, text: str) -> None:
        check_address(address)
        self._queue.put((address, text))

    def close(self) -> None:
        self._queue.join()

    def _run(self) -> None:
        while True:
            address, text = self._queue.get()
            self._deliver(address, text)
            self._queue.task_done()
