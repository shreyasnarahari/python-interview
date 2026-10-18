from collections.abc import Iterable, Iterator
from itertools import islice


def batched[T](values: Iterable[T], size: int) -> Iterator[tuple[T, ...]]:
    if size < 1:
        raise ValueError("size must be positive")
    iterator = iter(values)
    while chunk := tuple(islice(iterator, size)):
        yield chunk
