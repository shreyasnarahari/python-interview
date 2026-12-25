"""Reference for class-creation/diagnose.

1. Up to 3.13, the class dictionary contains "__annotations__" when the decorator runs. From 3.14
   it contains a function that computes the annotations on demand. The lookup in vars(cls) finds
   nothing, and the default {} turns that into an empty result instead of an error.
2. get_type_hints() evaluates every annotation at once, while the class is still being created.
   Even the name of the class itself does not exist at that moment.

Repair: ask the official function for the names, in a format that does not evaluate anything, and
evaluate only when somebody wants a type. By then, the module has been loaded completely.
"""

import inspect
import sys
from typing import get_type_hints


def _own_names(cls: type) -> tuple[str, ...]:
    if sys.version_info >= (3, 14):
        from annotationlib import Format, get_annotations

        return tuple(get_annotations(cls, format=Format.FORWARDREF))
    else:
        return tuple(inspect.get_annotations(cls))


def settings[T](cls: type[T]) -> type[T]:
    cls.__settings__ = _own_names(cls)  # type: ignore[attr-defined]
    return cls


def names_of(cls: type) -> tuple[str, ...]:
    names: tuple[str, ...] = vars(cls)["__settings__"]
    return names


def type_of(cls: type, name: str) -> object:
    if name not in names_of(cls):
        raise KeyError(name)
    return get_type_hints(cls)[name]
