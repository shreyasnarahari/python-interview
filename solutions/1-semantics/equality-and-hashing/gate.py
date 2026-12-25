"""Reference for equality-and-hashing/gate.

Texts, numbers and None stay as they are: they can be hashed, and they differ from each other in
the right way. Three things need a wrapper of their own. True equals 1 in Python, so booleans must
not look like numbers. Arrays and objects must not look like each other, or like anything else.

Each wrapper is a named class, and not a tuple with a tag, because a tuple of the same shape could
also come from somewhere else. Two frozen dataclasses of different classes are never equal.

A frozenset of pairs fits an object: it ignores the order, and a name appears only once.

Texts such as json.dumps(document, sort_keys=True) nearly work, and are often good enough. They
confuse nothing except 1 and 1.0, which get different texts.
"""

import math
from collections.abc import Hashable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class _Bool:
    value: bool


@dataclass(frozen=True, slots=True)
class _Array:
    items: tuple[Hashable, ...]


@dataclass(frozen=True, slots=True)
class _Object:
    members: frozenset[tuple[str, Hashable]]


def freeze(document: Any) -> Hashable:
    match document:
        case bool():  # before int, because every bool is one
            return _Bool(document)
        case None | str() | int():
            return document
        case float():
            if not math.isfinite(document):
                raise ValueError(f"{document} is not a JSON number")
            return document
        case list():
            return _Array(tuple(freeze(item) for item in document))
        case dict():
            if not all(isinstance(name, str) for name in document):
                raise TypeError("the names in a JSON object must be texts")
            return _Object(frozenset((name, freeze(value)) for name, value in document.items()))
    raise TypeError(f"{type(document).__name__} is not a JSON type")


def thaw(key: Hashable) -> Any:
    match key:
        case _Bool(value):
            return value
        case _Array(items):
            return [thaw(item) for item in items]
        case _Object(members):
            return {name: thaw(value) for name, value in members}
    return key
