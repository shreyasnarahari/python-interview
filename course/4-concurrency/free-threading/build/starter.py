"""A registry that works in one thread, and a way to measure what threads bring.

Registry looks harmless, and on a build with a GIL it survives almost any test. Make it safe for
threads, then measure your own work with measure() on a normal and on a free-threaded build:

    uv run --python 3.14 python work/4-concurrency/free-threading/build.py
    uv run --python 3.14t --no-project python work/4-concurrency/free-threading/build.py
"""

import time
from collections.abc import Callable
from dataclasses import dataclass


class Registry[T]:
    """Create named objects on first use, and count how often each one was asked for.

    From any number of threads:
    - get(name) always returns the same object for the same name. factory(name) is called once
      per name. It is fast, so other threads may wait for it.
    - Every finished get() is counted.
    - usage() returns a new dict from names to counts, in the order of their creation. It never
      fails because another thread adds a name at the same time, and it never contains a name
      with the count 0.
    """

    def __init__(self, factory: Callable[[str], T]) -> None:
        self._factory = factory
        self._objects: dict[str, T] = {}
        self._uses: dict[str, int] = {}

    def get(self, name: str) -> T:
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


def measure(
    work: Callable[[], object],
    *,
    threads: int = 4,
    repeats: int = 5,
    clock: Callable[[], float] = time.perf_counter,
) -> Measurement:
    """Compare calling work() several times in a row with calling it in several threads.

    - One sample of one_thread is the time for threads calls, one after the other. One sample of
      many_threads is the time for the same number of calls, each in a thread of its own, all at
      the same time.
    - Take repeats samples of each and return them all. Alternate between the two, and
      begin with one_thread.
    - python is the bare version number, such as "3.14.11".
    - gil_enabled says whether the GIL is on, and is read *after* the work: importing an
      extension module can turn the GIL back on. Python 3.12 cannot tell, and always has one.
    """
    raise NotImplementedError


def example() -> int:
    return sum(number * number % 7 for number in range(500_000))


if __name__ == "__main__":
    print(measure(example))
