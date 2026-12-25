"""Reference for processes/build.

parallel_reduce() reads the futures in the order of the chunks. That gives the right order for
combine() and makes "the first failure" well defined, at the price of noticing a failure in a
late chunk only when the earlier ones are done.

parallel_sum() is worth it only for large arrays: creating the block copies all numbers once.
For data that already lives in a file, mmap avoids even that copy.
"""

import multiprocessing
from array import array
from collections.abc import Callable, Iterable
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from functools import partial, reduce
from itertools import pairwise
from multiprocessing.shared_memory import SharedMemory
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


def _sum_part(name: str, bounds: tuple[int, int]) -> int:
    block = SharedMemory(name=name)
    try:
        assert block.buf is not None  # it is None only after close()
        # Release both views before close(), which refuses to unmap memory that is in use.
        with block.buf.cast("q") as numbers, numbers[slice(*bounds)] as part:
            return sum(part)
    finally:
        block.close()


def parallel_sum(
    numbers: "array[int]", *, workers: int = 2, start_method: str | None = None
) -> int:
    if workers < 1:
        raise ValueError("workers must be positive")
    if not numbers:
        return 0  # a block of shared memory cannot be empty
    size = len(numbers) * numbers.itemsize
    block = SharedMemory(create=True, size=size)
    try:
        assert block.buf is not None
        block.buf[:size] = memoryview(numbers).cast("B")
        edges = [len(numbers) * index // workers for index in range(workers + 1)]
        part = partial(_sum_part, block.name)
        total: int = parallel_reduce(
            pairwise(edges), part, add, workers=workers, start_method=start_method
        )
        return total
    finally:
        block.close()
        block.unlink()
