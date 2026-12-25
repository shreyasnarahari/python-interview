"""Reference for performance-investigation/diagnose.

The three numbers:

- "sort in place" sorted the data in its first call. The other four calls, and all calls of the
  variants after it, found sorted data. Python's sort needs only one pass for that.
- "sorted copy" is too small for the same reason, although it does nothing wrong itself.
- "lazy merge" returned a generator. The clock measured how long it takes to create one. The work
  would have begun with the first value that somebody asks for.

The repaired function says 1.35, 1.39 and 3.06 ms for the same data (CPython 3.15.3, Linux x86-64,
25 December 2026).

Nobody compared the results, so nobody noticed that the third one had none. And each variant ran as
one block, so a busy second would have hit only one of them.
"""

import statistics
import time
from collections.abc import Callable, Iterable, Mapping


def measure(
    variants: Mapping[str, Callable[[list[int]], Iterable[int]]],
    make_data: Callable[[], list[int]],
    rounds: int = 5,
    clock: Callable[[], float] = time.perf_counter,
) -> dict[str, float]:
    samples: dict[str, list[float]] = {name: [] for name in variants}
    expected: list[int] | None = None
    for _ in range(rounds):
        for name, function in variants.items():
            data = make_data()
            start = clock()
            values = list(function(data))
            samples[name].append(clock() - start)
            if expected is None:
                expected = values
            elif values != expected:
                raise ValueError(f"{name} returns other values")
    return {name: statistics.median(times) for name, times in samples.items()}
