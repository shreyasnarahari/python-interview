from collections.abc import Callable, Iterable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Record:
    name: str
    score: int


def max_by[T](values: Iterable[T], *, key: Callable[[T], int]) -> T:
    iterator = iter(values)
    try:
        best = next(iterator)
    except StopIteration:
        raise ValueError("max_by requires at least one item") from None
    best_score = key(best)
    for item in iterator:
        score = key(item)
        if score > best_score:
            best = item
            best_score = score
    return best
