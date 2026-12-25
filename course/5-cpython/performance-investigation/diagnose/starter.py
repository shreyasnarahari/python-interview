"""Symptom: the benchmark was clear, and the service got slower.

Three ways to put 10,000 readings into order were compared with this function:

- "sort in place" needs 0.056 ms;
- "sorted copy" needs 0.082 ms;
- "lazy merge" needs 0.0001 ms.

"Lazy merge" was put into the service, where it is the slowest of the three. The numbers were
measured, not invented. But measure() does not measure what it claims. It should:

- return the median time of each variant, in seconds, by name;
- give every call data of its own, fresh from make_data(). A variant may change its data, and the
  next call must not find it changed. Making the data is not part of the time;
- take the time until all values are there. A variant may return a list, or something that produces
  its values while somebody iterates over it. The caller will need all of them, so the time for
  reading each value once belongs to the variant;
- notice if a variant returns other values than the first one, in any call, and raise ValueError
  with its name;
- run one call of each variant after the other, round by round, so that all of them see the same
  good and bad moments of the machine.

Find out, for each of the three numbers above, which mistake has made it too small.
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
    data = make_data()
    result = {}
    for name, function in variants.items():
        samples = []
        for _ in range(rounds):
            start = clock()
            function(data)
            samples.append(clock() - start)
        result[name] = statistics.median(samples)
    return result
