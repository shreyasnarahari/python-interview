"""CI1: the most frequent keys, exactly. See ../../company-inspired/exercises.md."""

from collections.abc import Iterable
from pathlib import Path


def exact_top_k(
    keys: Iterable[int], k: int, scratch: Path, *, max_counters: int = 100_000
) -> list[tuple[int, int]]:
    """Return the k most frequent keys as (key, count), the highest count first.

    - Counts are exact. Equal counts are in the order of the keys. k may be 0, or larger than the
      number of different keys. A negative k and max_counters below 1 raise ValueError.
    - keys can be read once. They are any 64-bit integers, also negative ones, in any order.
    - Never keep more than max_counters different keys in memory at the same time, apart from the
      result. What does not fit goes into files in the folder scratch, which exists.
    - The distribution can be against you: all keys different, most of them in the same part of any
      partition by "key % n", or one key a million times.
    - When the function returns or raises, also because keys has raised, scratch is as it was.
    """
    raise NotImplementedError
