from collections.abc import Callable, Iterable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Record:
    name: str
    score: int


def max_by[T](values: Iterable[T], *, key: Callable[[T], int]) -> T:
    """Return the first item with the maximum key; reject an empty iterable."""
    raise NotImplementedError
