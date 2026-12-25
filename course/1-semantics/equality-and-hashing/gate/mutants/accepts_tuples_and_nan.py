# rejected by: test_what_is_not_json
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
            return document
        case list() | tuple():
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
