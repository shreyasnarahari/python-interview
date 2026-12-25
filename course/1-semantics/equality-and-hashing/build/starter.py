"""Three tools that depend on what "the same" means."""

from collections.abc import Callable, Iterable, Iterator, Mapping, MutableMapping
from typing import Any


def unique[T](values: Iterable[T], *, key: Callable[[T], Any] | None = None) -> list[T]:
    """Return the first of all equal values, in the order in which they come.

    - With a key, values are the same if their keys are equal. The key is computed once for each
      value.
    - It works for values that cannot be hashed as well, such as lists.
    - For values that can be hashed, the work grows with the number of values, not with its
      square. The values are read once.
    """
    raise NotImplementedError


def top(words: Iterable[str], k: int) -> list[tuple[str, int]]:
    """Return the k most frequent words with their counts.

    - Higher counts come first. Words with the same count are in alphabetical order, also when
      only some of them fit into the result.
    - There may be fewer than k different words. A negative k raises ValueError.
    """
    raise NotImplementedError


class CaseInsensitiveDict[V](MutableMapping[str, V]):
    """A dict for texts that does not distinguish upper and lower case.

    headers = CaseInsensitiveDict({"Content-Type": "text/html"})
    headers["content-type"]        # "text/html"

    - It also knows that "straße" and "STRASSE" are the same word.
    - Iterating gives the keys as they were written first, in the order of their insertion. As in
      a dict, a new value for an existing key changes neither its spelling nor its place.
    - It is equal to another mapping, also to an ordinary dict, if both have the same values for
      the same keys, whatever their spelling. A mapping that has a key twice in different
      spellings with different values is not equal to anything here.
    - Asking whether something is in it, or getting it, works for any object. Something that is
      not a text is simply not there. Setting such a key raises TypeError.
    - It can change, so it cannot be hashed.
    """

    def __init__(self, items: Mapping[str, V] | Iterable[tuple[str, V]] = ()) -> None:
        raise NotImplementedError

    def __getitem__(self, key: str) -> V:
        raise NotImplementedError

    def __setitem__(self, key: str, value: V) -> None:
        raise NotImplementedError

    def __delitem__(self, key: str) -> None:
        raise NotImplementedError

    def __iter__(self) -> Iterator[str]:
        raise NotImplementedError

    def __len__(self) -> int:
        raise NotImplementedError
