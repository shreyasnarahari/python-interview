"""Reference for typing/gate.

Variance needs no keyword. With the syntax [S, T], the checker infers it from the use: S appears
only as a parameter, so it is contravariant, and T only as a result, so it is covariant.

The order of the overloads of apply() matters, because a list may fit both. The checker takes the
first one that matches.

Host keeps values of many types under names, so the connection between a slot and its value is lost
inside the dictionary. isinstance() with the kind of the slot brings it back, and also catches two
slots with the same name and different kinds.
"""

import sys
from collections.abc import Sequence
from typing import Protocol, overload

if sys.version_info >= (3, 13):
    from typing import TypeIs
else:
    from typing_extensions import TypeIs


class Loader[S, T](Protocol):
    def load(self, data: S, /) -> T: ...


class _Missing:
    pass


_MISSING = _Missing()


def is_batch[S](data: S | list[S]) -> TypeIs[list[S]]:
    return isinstance(data, list)


@overload
def apply[S, T](loader: Loader[S, T], data: list[S]) -> list[T]: ...
@overload
def apply[S, T](loader: Loader[S, T], data: S) -> T: ...
def apply[S, T](loader: Loader[S, T], data: S | list[S]) -> T | list[T]:
    """Load one piece of data, or each piece in a list."""
    if is_batch(data):
        return [loader.load(item) for item in data]
    return loader.load(data)


def first_result[S, T](loaders: Sequence[Loader[S, T]], data: S) -> T:
    """Return the result of the first loader that does not raise ValueError."""
    for loader in loaders:
        try:
            return loader.load(data)
        except ValueError:
            continue
    raise ValueError("no loader accepts this data")


class Slot[T]:
    """A named place for a value of one type."""

    def __init__(self, name: str, kind: type[T]) -> None:
        self.name = name
        self.kind = kind


class Host:
    def __init__(self) -> None:
        self._values: dict[str, object] = {}

    def provide[T](self, slot: Slot[T], value: T) -> None:
        if not isinstance(value, slot.kind):
            raise TypeError(f"{slot.name} needs {slot.kind.__name__}")
        self._values[slot.name] = value

    @overload
    def get[T](self, slot: Slot[T]) -> T: ...
    @overload
    def get[T, D](self, slot: Slot[T], default: D) -> T | D: ...
    def get[T, D](self, slot: Slot[T], default: D | _Missing = _MISSING) -> T | D:
        value = self._values.get(slot.name, _MISSING)
        if isinstance(value, slot.kind):
            return value
        if isinstance(default, _Missing):
            raise KeyError(slot.name)
        return default
