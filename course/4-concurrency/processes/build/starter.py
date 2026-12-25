"""Spread work over processes, and share a large block of numbers without copying it."""

from array import array
from collections.abc import Callable, Iterable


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
    """Compute function(chunk) for every chunk in a ProcessPoolExecutor and combine the results.

    - The result equals functools.reduce(combine, map(function, chunks)). combine() runs in the
      calling process, in the order of the chunks, whichever chunk ends first.
    - Each chunk is one task. The caller decides how large a task is.
    - It works with every start method that the platform has. None means the default one.
    - If function raises, raise ChunkError with the position of the chunk, and keep the original
      error as its __cause__. If several chunks fail, name the first one. Chunks that have not
      been handed to a worker by then never start.
    - If a worker process dies, the BrokenProcessPool error of the pool reaches the caller.
    - Raise ValueError if there are no chunks, or for fewer than one worker.
    """
    raise NotImplementedError


def parallel_sum(
    numbers: "array[int]", *, workers: int = 2, start_method: str | None = None
) -> int:
    """Add up an array with type code "q" without sending the numbers to the workers.

    - Put the numbers into one multiprocessing.shared_memory.SharedMemory block. A task contains
      only what a worker needs to find its part, far less than 1,000 bytes.
    - Create at most 4 tasks per worker, whatever the length of the array is.
    - No block of shared memory is left when the function ends, also if it fails halfway.
    - An empty array gives 0. Fewer than one worker raises ValueError.
    """
    raise NotImplementedError
