# rejected by: test_the_time_until_the_last_value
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
            result = function(data)
            samples[name].append(clock() - start)
            values = list(result)
            if expected is None:
                expected = values
            elif values != expected:
                raise ValueError(f"{name} returns other values")
    return {name: statistics.median(times) for name, times in samples.items()}
