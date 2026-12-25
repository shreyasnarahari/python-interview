# rejected by: test_usage_while_names_are_added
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
        result = {}
        for name, count in self._uses.items():
            result[name] = count
        return result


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
