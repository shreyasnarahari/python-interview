import random
import threading
import time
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
        self._busy = False
        self._queue: Queue[tuple[str, str] | None] = Queue()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def send(self, address: str, text: str) -> None:
        check_address(address)
        self._queue.put((address, text))
        while not self._queue.empty() or self._busy:
            time.sleep(0.001)

    def close(self) -> None:
        self._queue.put(None)
        self._thread.join()

    def _run(self) -> None:
        while (mail := self._queue.get()) is not None:
            address, text = mail
            self._busy = True
            try:
                self._deliver(address, text)
            except Exception:
                self.failures.append(address)
            self._busy = False
