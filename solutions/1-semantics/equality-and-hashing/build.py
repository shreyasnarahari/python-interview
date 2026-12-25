"""Reference for equality-and-hashing/build.

unique() uses a set for what can be hashed and a list for the rest. A value from one can be equal
to a value from the other only for unusual types, so both are kept apart.

top() puts "higher count first, then the word" into one key. heapq.nsmallest() then needs memory
only for k entries besides the counts, and handles ties as sorted() would.

CaseInsensitiveDict stores both forms: the folded key to find an entry, and the original one to
show it. MutableMapping builds everything else from the five methods, but its __eq__ compares the
spelling, so that one is written by hand. A class with __eq__ and without __hash__ cannot be
hashed, which is what we want.
"""

import heapq
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping, MutableMapping
from typing import Any


def unique[T](values: Iterable[T], *, key: Callable[[T], Any] | None = None) -> list[T]:
    result: list[T] = []
    seen: set[Any] = set()
    seen_unhashable: list[Any] = []
    for value in values:
        mark = value if key is None else key(value)
        try:
            is_new = mark not in seen
            if is_new:
                seen.add(mark)
        except TypeError:
            is_new = mark not in seen_unhashable
            if is_new:
                seen_unhashable.append(mark)
        if is_new:
            result.append(value)
    return result


def top(words: Iterable[str], k: int) -> list[tuple[str, int]]:
    if k < 0:
        raise ValueError("k must not be negative")
    counts = Counter(words)
    return heapq.nsmallest(k, counts.items(), key=lambda item: (-item[1], item[0]))


class CaseInsensitiveDict[V](MutableMapping[str, V]):
    """A dict for texts that does not distinguish upper and lower case."""

    def __init__(self, items: Mapping[str, V] | Iterable[tuple[str, V]] = ()) -> None:
        self._entries: dict[str, tuple[str, V]] = {}
        self.update(items)

    def __getitem__(self, key: str) -> V:
        if not isinstance(key, str):
            raise KeyError(key)
        return self._entries[key.casefold()][1]

    def __setitem__(self, key: str, value: V) -> None:
        if not isinstance(key, str):
            raise TypeError(f"keys must be texts, not {type(key).__name__}")
        folded = key.casefold()
        spelling = self._entries[folded][0] if folded in self._entries else key
        self._entries[folded] = (spelling, value)

    def __delitem__(self, key: str) -> None:
        if not isinstance(key, str):
            raise KeyError(key)
        del self._entries[key.casefold()]

    def __iter__(self) -> Iterator[str]:
        return (spelling for spelling, _ in self._entries.values())

    def __len__(self) -> int:
        return len(self._entries)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Mapping):
            return NotImplemented
        # Go through both sides: other may have keys that are not texts, or one key twice.
        return all(key in self and self[key] == other[key] for key in other) and (
            {key.casefold() for key in other} == self._entries.keys()
        )

    def __repr__(self) -> str:
        return f"CaseInsensitiveDict({dict(self)!r})"
