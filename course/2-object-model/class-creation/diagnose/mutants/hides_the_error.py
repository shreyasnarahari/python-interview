# rejected by: test_names_that_are_defined_later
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
    try:
        get_type_hints(cls)
        names = _own_names(cls)
    except NameError:
        names = ()
    cls.__settings__ = names  # type: ignore[attr-defined]
    return cls


def names_of(cls: type) -> tuple[str, ...]:
    names: tuple[str, ...] = vars(cls)["__settings__"]
    return names


def type_of(cls: type, name: str) -> object:
    if name not in names_of(cls):
        raise KeyError(name)
    return get_type_hints(cls)[name]
