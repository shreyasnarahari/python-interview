"""Reference for iteration/build.

batches() checks its argument in an ordinary function and returns a generator. If the check were
in the generator itself, it would run at the first next(), far away from the wrong call.

Peekable keeps the item that it has read ahead in a list with room for one. An empty list means
"nothing read ahead", so None needs no special treatment.

merge_sorted() puts (key, number of the source, item) into a heap. The number decides between
equal keys, and as it is different for every source, the items are never compared.

Closing a generator that has not started does not run any of its code, so its "finally" would not
close the sources. merge_sorted() therefore starts the generator itself, up to a first yield that
the caller never sees.
"""

import heapq
from collections.abc import Callable, Generator, Iterable, Iterator
from itertools import islice
from typing import Any


def batches[T](values: Iterable[T], size: int) -> Iterator[list[T]]:
    if size < 1:
        raise ValueError("size must be positive")

    def generate() -> Iterator[list[T]]:
        iterator = iter(values)
        while batch := list(islice(iterator, size)):
            yield batch

    return generate()


class _Missing:
    pass


_MISSING = _Missing()


class Peekable[T]:
    """An iterator that can show its next item without taking it."""

    def __init__(self, source: Iterable[T]) -> None:
        self._source = iter(source)
        self._ahead: list[T] = []
        self._ended = False

    def __iter__(self) -> Iterator[T]:
        return self

    def __next__(self) -> T:
        if not self._fill():
            raise StopIteration
        return self._ahead.pop()

    def __bool__(self) -> bool:
        return self._fill()

    def _fill(self) -> bool:
        """Make sure that an item is ready. Return False at the end."""
        if not self._ahead and not self._ended:
            try:
                self._ahead.append(next(self._source))
            except StopIteration:
                self._ended = True
        return bool(self._ahead)

    def peek[D](self, default: D | _Missing = _MISSING) -> T | D:
        if self._fill():
            return self._ahead[0]
        if isinstance(default, _Missing):
            raise StopIteration
        return default


def merge_sorted[T](
    *sources: Iterable[T], key: Callable[[T], Any] = lambda item: item
) -> Generator[T]:
    stream = _merge_sorted(sources, key)
    next(stream)  # go to the first yield, which is inside of "try"
    return stream


def _merge_sorted[T](sources: tuple[Iterable[T], ...], key: Callable[[T], Any]) -> Generator[T]:
    heap: list[tuple[Any, int, T]] = []
    try:
        yield None  # type: ignore[misc]
        iterators = [iter(source) for source in sources]
        for number, iterator in enumerate(iterators):
            for item in iterator:
                heap.append((key(item), number, item))
                break
        heapq.heapify(heap)
        while heap:
            _, number, item = heap[0]
            yield item
            for following in iterators[number]:
                heapq.heapreplace(heap, (key(following), number, following))
                break
            else:
                heapq.heappop(heap)
    finally:
        _close_all(sources)


def _close_all(sources: Iterable[object]) -> None:
    for source in sources:
        close = getattr(source, "close", None)
        if close is not None:
            close()
