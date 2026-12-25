"""Reference for free-threading/build.

One lock covers both dictionaries, because the invariant connects them: a name is in _objects
exactly if its count in _uses is at least 1. usage() needs the lock as well. Copying a dict while
another thread adds to it is not safe in a loop.

Measured on 25 December 2026 (Linux x86-64, 8 CPUs), medians for a similar workload: 394 ms in
one thread and 394 ms in four on 3.14.11; 406 ms and 144 ms on free-threaded 3.14.11.
"""

import sys
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass


class Registry[T]:
    """Create named objects on first use, and count how often each one was asked for."""

    def __init__(self, factory: Callable[[str], T]) -> None:
        self._factory = factory
        self._lock = threading.Lock()
        self._objects: dict[str, T] = {}
        self._uses: dict[str, int] = {}

    def get(self, name: str) -> T:
        with self._lock:
            if name not in self._objects:
                self._objects[name] = self._factory(name)
                self._uses[name] = 0
            self._uses[name] += 1
            return self._objects[name]

    def usage(self) -> dict[str, int]:
        with self._lock:
            return dict(self._uses)


@dataclass(frozen=True)
class Measurement:
    python: str
    gil_enabled: bool
    one_thread: tuple[float, ...]
    many_threads: tuple[float, ...]


def _gil_enabled() -> bool:
    probe = getattr(sys, "_is_gil_enabled", None)
    return True if probe is None else bool(probe())


def measure(
    work: Callable[[], object],
    *,
    threads: int = 4,
    repeats: int = 5,
    clock: Callable[[], float] = time.perf_counter,
) -> Measurement:
    one: list[float] = []
    many: list[float] = []
    all_ready = threading.Barrier(threads)

    def together() -> None:
        all_ready.wait()  # otherwise a quick thread could take two of the calls
        work()

    with ThreadPoolExecutor(threads) as pool:
        for _ in range(repeats):
            start = clock()
            for _ in range(threads):
                work()
            one.append(clock() - start)

            start = clock()
            for future in [pool.submit(together) for _ in range(threads)]:
                future.result()
            many.append(clock() - start)
    return Measurement(sys.version.split()[0], _gil_enabled(), tuple(one), tuple(many))


def example() -> int:
    return sum(number * number % 7 for number in range(500_000))


if __name__ == "__main__":
    print(measure(example))
