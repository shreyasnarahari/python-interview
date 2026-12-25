"""Run the same jobs in four ways, so that you can choose with data instead of by reputation."""

from collections.abc import Callable, Sequence

WAYS = ("serial", "threads", "processes", "interpreters")


class JobError(Exception):
    """A job has failed. "position" is its place in the list of items, beginning with 0."""

    def __init__(self, position: int, reason: str) -> None:
        super().__init__(f"job {position}: {reason}")
        self.position = position


def computes_in_parallel(way: str) -> bool:
    """Say whether several jobs in Python code can run at the same moment, in this very process.

    The answer for "threads" depends on whether the GIL is switched on now, not only on the build.
    "interpreters" is False if this version of Python cannot run them. Raise ValueError for an
    unknown way.
    """
    raise NotImplementedError


def run[T, R](
    way: str, function: Callable[[T], R], items: Sequence[T], *, workers: int = 4
) -> list[R]:
    """Call function(item) for each item in the given way, and return the results in order.

    - "serial" is a loop. The others use a pool from concurrent.futures with this many workers.
      Pool, threads, processes and interpreters are gone when the function returns or raises.
    - Interpreters need Python 3.14. Before, raise RuntimeError with a text that says so. An
      unknown way is a ValueError.
    - An item can be a memoryview of large data. Threads and interpreters get the view itself, so
      that nothing is copied, and a job that writes into it changes the original. Nobody can send a
      view to another process, so processes get the bytes.
    - If a job raises an exception, raise JobError for the first item, in order, that has failed.
      It looks the same in all four ways: its cause has the class and the text of the original
      error, and its own text contains both.
    """
    raise NotImplementedError
