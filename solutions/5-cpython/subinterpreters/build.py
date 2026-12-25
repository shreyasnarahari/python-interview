"""Reference for subinterpreters/build.

The four ways differ in what they share. Threads share everything, so nothing has to travel. A
process and an interpreter have modules and objects of their own: functions are found again by their
name, and arguments and results are copied. The exception is a memoryview, which another interpreter
can look at directly, because it lives in the same process.

The GIL question has two halves. Each interpreter has a GIL of its own, so they compute in parallel
on every build that has them. Threads only do if there is no GIL, and an old extension module may
have switched it on again in a free-threaded build. So ask sys, not sysconfig.

A pool of interpreters raises the original class of error, with ExecutionFailed as its cause. A pool
of processes does nearly the same with a text. So one "except" is enough here.
"""

import sys
from collections.abc import Callable, Sequence
from concurrent import futures
from typing import Any

WAYS = ("serial", "threads", "processes", "interpreters")


class JobError(Exception):
    def __init__(self, position: int, reason: str) -> None:
        super().__init__(f"job {position}: {reason}")
        self.position = position


def _check(way: str) -> None:
    if way not in WAYS:
        raise ValueError(f"unknown way {way!r}, choose one of {', '.join(WAYS)}")


def computes_in_parallel(way: str) -> bool:
    _check(way)
    if way == "threads":
        gil_enabled = getattr(sys, "_is_gil_enabled", lambda: True)  # new in 3.13
        return not gil_enabled()
    return way == "processes" or (way == "interpreters" and sys.version_info >= (3, 14))


def _pool(way: str, workers: int) -> futures.Executor:
    if way == "threads":
        return futures.ThreadPoolExecutor(workers)
    if way == "processes":
        return futures.ProcessPoolExecutor(workers)
    if sys.version_info >= (3, 14):
        return futures.InterpreterPoolExecutor(workers)
    else:
        raise RuntimeError("running code in other interpreters needs Python 3.14")


def _collect[R](results: Sequence[Callable[[], R]]) -> list[R]:
    found = []
    for position, result in enumerate(results):
        try:
            found.append(result())
        except Exception as error:
            raise JobError(position, f"{type(error).__name__}: {error}") from error
    return found


def run[T, R](
    way: str, function: Callable[[T], R], items: Sequence[T], *, workers: int = 4
) -> list[R]:
    _check(way)
    if way == "serial":
        return _collect([lambda item=item: function(item) for item in items])  # type: ignore[misc]
    with _pool(way, workers) as pool:
        jobs = []
        for item in items:
            sent: Any = item
            if way == "processes" and isinstance(item, memoryview):
                sent = item.tobytes()
            jobs.append(pool.submit(function, sent))
        try:
            return _collect([job.result for job in jobs])
        except JobError:
            pool.shutdown(wait=True, cancel_futures=True)
            raise
