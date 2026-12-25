"""Four small pieces of work that ask for different things. Do not change this file."""

import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any


def count_primes(limits: tuple[int, int]) -> int:
    """Nothing but Python code."""
    first, last = limits
    found = 0
    for number in range(max(first, 2), last):
        for divisor in range(2, int(number**0.5) + 1):
            if number % divisor == 0:
                break
        else:
            found += 1
    return found


def fetch(number: int) -> int:
    """Stands for a request to another service."""
    time.sleep(0.05)
    return number


def add_one(number: int) -> int:
    """Hardly any work at all."""
    return number + 1


def sample(data: memoryview | bytes) -> int:
    """Looks at every second byte of a large table."""
    return sum(data[::2])


@dataclass(frozen=True)
class Workload:
    function: Callable[[Any], int]
    items: Sequence[Any]
    workers: int


def workloads() -> dict[str, Workload]:
    table = memoryview(bytes(range(256)) * 800_000)  # 200 MB, only for reading
    quarter = len(table) // 4
    return {
        "compute": Workload(count_primes, [(k * 40_000, (k + 1) * 40_000) for k in range(8)], 4),
        "wait": Workload(fetch, range(20), 20),
        "tiny": Workload(add_one, range(2_000), 4),
        "large": Workload(sample, [table[k * quarter : (k + 1) * quarter] for k in range(4)], 4),
    }
