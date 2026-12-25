"""A bounded cache for expensive values, shared by many threads."""

from collections.abc import Callable, Hashable


class ComputeCache[K: Hashable, V]:
    """Remember the results of slow computations.

    - get_or_compute(key, compute) returns the stored value. If there is none, it calls
      compute() and stores the result.
    - When several threads ask for the same missing key, one of them computes. The others wait
      and get the same value.
    - Threads that ask for different keys never wait for each other's compute(). A compute()
      may even call get_or_compute() for another key.
    - If compute() raises, the error reaches every thread that waited for this computation.
      Nothing is stored, so the next call for the key tries again.
    - The cache keeps at most capacity values, and no thread ever sees len(cache) above it.
      When there are too many, the value that was used longest ago goes first. Reading a value
      counts as using it.
    - A capacity below 1 raises ValueError.
    """

    def __init__(self, capacity: int) -> None:
        raise NotImplementedError

    def __len__(self) -> int:
        raise NotImplementedError

    def get_or_compute(self, key: K, compute: Callable[[], V]) -> V:
        raise NotImplementedError
