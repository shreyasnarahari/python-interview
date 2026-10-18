from collections.abc import Iterable, Iterator


def batched[T](values: Iterable[T], size: int) -> Iterator[tuple[T, ...]]:
    """Yield tuples of at most size items; reject size < 1 and preserve order."""
    raise NotImplementedError
