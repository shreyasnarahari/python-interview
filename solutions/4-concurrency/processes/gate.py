"""Reference for processes/gate.

The guess: a round trip costs about 250 microseconds and one step of work() about 0.05. With 4
workers, processes save at most three quarters of the serial time, so they should start to win
when a task takes some hundred microseconds, which is a few thousand steps.

What would change: more CPUs help only with more workers, and move the crossover little,
because the cost of a round trip stays. "spawn" changes the start of the pool, which is not
part of these times. A large result has to be pickled and copied, which adds a cost that grows
with the task, so there may be no crossover at all.
"""

import multiprocessing
import os
import platform
import time
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from functools import partial
from pprint import pprint
from statistics import median

TASKS = 64
WORKERS = 4


@dataclass(frozen=True)
class Sample:
    """Raw times in seconds for one task size, in the order in which they were measured."""

    size: int
    serial: tuple[float, ...]
    parallel: tuple[float, ...]


@dataclass(frozen=True)
class Report:
    python: str = ""
    platform: str = ""
    cpus: int = 0
    workers: int = 0
    start_method: str = ""
    samples: tuple[Sample, ...] = ()
    crossover: int | None = None
    conclusion: str = ""


class DifferentResultsError(Exception):
    """The two variants did not compute the same thing, so comparing their speed is pointless."""


def work(size: int) -> int:
    """The workload: one task of the given size. Do not change it."""
    return sum(value * value % 97 for value in range(size))


def run_serial(size: int) -> int:
    return sum(work(size) for _ in range(TASKS))


def run_parallel(pool: ProcessPoolExecutor, size: int) -> int:
    return sum(pool.map(work, [size] * TASKS))


def measure(
    serial: Callable[[int], int],
    parallel: Callable[[int], int],
    sizes: Sequence[int],
    *,
    repeats: int,
    clock: Callable[[], float] = time.perf_counter,
) -> list[Sample]:
    """Time both variants for each size and return all raw samples.

    - Call each variant once before the first timed call. Otherwise the first sample contains
      the start of the worker processes.
    - For each size, take repeats samples of each variant, and alternate between the two
      variants. Then a slow moment of the machine hits both.
    - Read the clock directly before and after a call, and time nothing else.
    - Raise DifferentResultsError if the variants ever return different results.
    """

    def timed(variant: Callable[[int], int], size: int) -> tuple[float, int]:
        start = clock()
        result = variant(size)
        return clock() - start, result

    if sizes:
        serial(sizes[0])
        parallel(sizes[0])
    samples = []
    for size in sizes:
        times: tuple[list[float], list[float]] = ([], [])
        for _ in range(repeats):
            serial_time, expected = timed(serial, size)
            parallel_time, result = timed(parallel, size)
            if result != expected:
                raise DifferentResultsError(f"size {size}: {result} instead of {expected}")
            times[0].append(serial_time)
            times[1].append(parallel_time)
        samples.append(Sample(size, tuple(times[0]), tuple(times[1])))
    return samples


def crossover(samples: Sequence[Sample]) -> int | None:
    """Return the smallest size from which processes win, or None if there is none.

    Processes win at a size if their median time is below the serial median. They must also win
    at every larger size, so that one lucky measurement does not count. The samples may come in
    any order of sizes.
    """
    found = None
    for sample in sorted(samples, key=lambda sample: sample.size, reverse=True):
        if median(sample.parallel) >= median(sample.serial):
            break
        found = sample.size
    return found


REPORT = Report(
    python="3.15.3",
    platform="Linux-6.18.58.1-microsoft-standard-WSL2-x86_64-with-glibc2.43",
    cpus=8,
    workers=4,
    start_method="forkserver",
    samples=(
        Sample(
            10,
            serial=(0.000157, 7.2e-05, 6.5e-05, 5e-05, 8.3e-05, 4.7e-05, 8e-05),
            parallel=(0.019907, 0.021852, 0.02138, 0.02065, 0.018919, 0.019237, 0.018694),
        ),
        Sample(
            100,
            serial=(0.000334, 0.000332, 0.000312, 0.000609, 0.000301, 0.00028, 0.000282),
            parallel=(0.017889, 0.017701, 0.01808, 0.01666, 0.018076, 0.018024, 0.017189),
        ),
        Sample(
            1000,
            serial=(0.002869, 0.002869, 0.003086, 0.002682, 0.003155, 0.002975, 0.002934),
            parallel=(0.017628, 0.016147, 0.018169, 0.01922, 0.017635, 0.017205, 0.018398),
        ),
        Sample(
            3000,
            serial=(0.009076, 0.010671, 0.009874, 0.008798, 0.01429, 0.008919, 0.008963),
            parallel=(0.018182, 0.017907, 0.018154, 0.017553, 0.016875, 0.017077, 0.01738),
        ),
        Sample(
            10000,
            serial=(0.029994, 0.030852, 0.030569, 0.029842, 0.031102, 0.029862, 0.030086),
            parallel=(0.017348, 0.017365, 0.016638, 0.018886, 0.017256, 0.019084, 0.019793),
        ),
        Sample(
            30000,
            serial=(0.092402, 0.095617, 0.090952, 0.092351, 0.091723, 0.089918, 0.091051),
            parallel=(0.050081, 0.047926, 0.039685, 0.035539, 0.036523, 0.035862, 0.038367),
        ),
    ),
    crossover=10000,
    conclusion=(
        "Processes win from a task size of 10000 on. At 3000, the round trips still cost more "
        "than four workers save. The true crossover lies between these two sizes. The result "
        "is for tiny arguments and results; larger ones would move it up."
    ),
)


def main() -> None:
    context = multiprocessing.get_context()
    with ProcessPoolExecutor(WORKERS, mp_context=context) as pool:
        sizes = [10, 100, 1_000, 3_000, 10_000, 30_000]
        samples = measure(run_serial, partial(run_parallel, pool), sizes, repeats=7)
    rounded = tuple(
        Sample(
            sample.size,
            tuple(round(value, 6) for value in sample.serial),
            tuple(round(value, 6) for value in sample.parallel),
        )
        for sample in samples
    )
    report = Report(
        python=platform.python_version(),
        platform=platform.platform(),
        cpus=os.cpu_count() or 0,
        workers=WORKERS,
        start_method=context.get_start_method(),
        samples=rounded,
    )
    pprint(replace(report, crossover=crossover(rounded)), width=96)


if __name__ == "__main__":
    main()
