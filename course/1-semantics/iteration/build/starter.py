"""Three tools for streams that may be endless, slow, or expensive to read."""

from collections.abc import Callable, Generator, Iterable, Iterator
from typing import Any


def batches[T](values: Iterable[T], size: int) -> Iterator[list[T]]:
    """Yield lists of size items, in order. The last list may be shorter.

    - Read only what is needed for the list that is asked for. Nothing is read before the first
      one is asked for.
    - Every list is a new object. The caller may keep it or change it.
    - A size below 1 raises ValueError at the call, not at the first list.
    """
    raise NotImplementedError


class Peekable[T]:
    """An iterator that can show its next item without taking it.

    items = Peekable("abc")
    items.peek()        # "a"
    next(items)         # "a"

    - peek() returns the next item and leaves it there. At the end, peek(default) returns the
      default, and peek() without a default raises StopIteration.
    - bool(items) says whether there is another item.
    - It reads one item ahead at most, and only when peek() or bool() need it.
    - None and other false values are items like any other.
    - Once the source has ended, it is never asked again.
    """

    def __init__(self, source: Iterable[T]) -> None:
        raise NotImplementedError

    def __iter__(self) -> Iterator[T]:
        raise NotImplementedError

    def __next__(self) -> T:
        raise NotImplementedError


def merge_sorted[T](
    *sources: Iterable[T], key: Callable[[T], Any] = lambda item: item
) -> Generator[T]:
    """Merge sources that are sorted by key into one sorted stream.

    - It works for endless sources, and holds one item of each source at a time.
    - If items have equal keys, those of an earlier source come first. Items are never compared
      with each other, only their keys. key() is called once for each item.
    - When the stream ends, fails, or is closed by the caller, all sources that have a close()
      method are closed, in the order of the arguments. That also holds for sources that were not
      read to the end or not read at all.
    """
    raise NotImplementedError
