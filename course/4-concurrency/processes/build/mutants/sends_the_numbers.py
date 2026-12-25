# rejected by: test_sum_sends_no_numbers_and_leaves_no_block
import multiprocessing
from array import array
from collections.abc import Callable, Iterable
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from functools import reduce
from itertools import pairwise
from operator import add


class ChunkError(Exception):
    """One chunk failed. The original error is in __cause__."""

    def __init__(self, index: int) -> None:
        super().__init__(f"chunk {index} failed")
        self.index = index


def parallel_reduce[T, R](
    chunks: Iterable[T],
    function: Callable[[T], R],
    combine: Callable[[R, R], R],
    *,
    workers: int = 2,
    start_method: str | None = None,
) -> R:
    if workers < 1:
        raise ValueError("workers must be positive")
    waiting = list(chunks)
    if not waiting:
        raise ValueError("there must be at least one chunk")
    context = multiprocessing.get_context(start_method)
    results: list[R] = []
    with ProcessPoolExecutor(max_workers=workers, mp_context=context) as pool:
        futures = [pool.submit(function, chunk) for chunk in waiting]
        for index, future in enumerate(futures):
            try:
                results.append(future.result())
            except BrokenProcessPool:
                raise
            except Exception as error:
                pool.shutdown(wait=False, cancel_futures=True)
                raise ChunkError(index) from error
    return reduce(combine, results)


def parallel_sum(
    numbers: "array[int]", *, workers: int = 2, start_method: str | None = None
) -> int:
    if workers < 1:
        raise ValueError("workers must be positive")
    if not numbers:
        return 0
    edges = [len(numbers) * index // workers for index in range(workers + 1)]
    parts = [numbers[start:stop] for start, stop in pairwise(edges)]
    return parallel_reduce(parts, sum, add, workers=workers, start_method=start_method)
