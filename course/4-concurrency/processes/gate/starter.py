"""Gate: find the task size at which processes beat a plain loop. See brief.md."""

import multiprocessing
import os
import platform
import time
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from functools import partial
from pprint import pprint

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
    raise NotImplementedError


def crossover(samples: Sequence[Sample]) -> int | None:
    """Return the smallest size from which processes win, or None if there is none.

    Processes win at a size if their median time is below the serial median. They must also win
    at every larger size, so that one lucky measurement does not count. The samples may come in
    any order of sizes.
    """
    raise NotImplementedError


REPORT = Report()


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
