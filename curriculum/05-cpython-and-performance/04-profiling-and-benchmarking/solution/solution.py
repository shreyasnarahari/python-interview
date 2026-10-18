import statistics
import time
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Measurements:
    samples: tuple[float, ...]

    @property
    def best(self) -> float:
        return min(self.samples)

    @property
    def median(self) -> float:
        return statistics.median(self.samples)


def time_calls(function: Callable[[], int], repeats: int = 5) -> Measurements:
    if repeats < 3:
        raise ValueError("at least three repeats are required")
    expected = function()
    samples: list[float] = []
    for _ in range(repeats):
        start = time.perf_counter()
        result = function()
        elapsed = time.perf_counter() - start
        if result != expected:
            raise ValueError("benchmark function returned nondeterministic results")
        samples.append(elapsed)
    return Measurements(tuple(samples))
