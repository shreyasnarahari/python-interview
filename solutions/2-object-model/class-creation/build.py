"""Reference for class-creation/build.

A decorator is enough, because everything happens after the class exists. It needs no metaclass
and no base class, and it does not affect subclasses that are not decorated.

The version switch is in one function. Up to 3.13 the annotations are a dictionary in the class.
From 3.14 they are a function that computes them when asked, and the format STRING gives their
text without evaluating any name.
"""

import inspect
import re
import sys
from typing import Any

_MISSING = object()
# With the future import, the text of a quoted annotation has quotes inside.
_CLASS_VARIABLE = re.compile(r"""['"]?(\w+\.)*ClassVar\b""")


def _own_annotations(cls: type) -> dict[str, str]:
    """The annotations of this class alone, as text."""
    if sys.version_info >= (3, 14):
        from annotationlib import Format, get_annotations

        return dict(get_annotations(cls, format=Format.STRING))
    else:
        # For a real type, repr() gives "typing.ClassVar[int]" or "<class 'int'>". That is enough
        # to recognize a ClassVar.
        found = inspect.get_annotations(cls)
        return {n: item if isinstance(item, str) else repr(item) for n, item in found.items()}


def _fields(cls: type) -> dict[str, object]:
    """Map the names of all fields to their defaults."""
    fields: dict[str, object] = {}
    for base in reversed(cls.__mro__[1:]):
        fields |= vars(base).get("__record_fields__", {})
    for name, text in _own_annotations(cls).items():
        if not _CLASS_VARIABLE.match(text):
            fields[name] = vars(cls).get(name, _MISSING)
    return fields


def _signature(cls: type, fields: dict[str, object]) -> inspect.Signature:
    parameters: list[inspect.Parameter] = []
    for name, default in fields.items():
        if default is _MISSING:
            if parameters and parameters[-1].default is not inspect.Parameter.empty:
                raise TypeError(f"{cls.__name__}.{name} has no default, but follows one that has")
            default = inspect.Parameter.empty
        elif isinstance(default, list | dict | set):
            raise TypeError(f"the default of {cls.__name__}.{name} would be shared by all objects")
        kind = inspect.Parameter.POSITIONAL_OR_KEYWORD
        parameters.append(inspect.Parameter(name, kind, default=default))
    return inspect.Signature(parameters)


def record[T](cls: type[T]) -> type[T]:
    fields = _fields(cls)
    signature = _signature(cls, fields)

    def __init__(self: Any, *args: object, **kwargs: object) -> None:
        bound = signature.bind(*args, **kwargs)
        bound.apply_defaults()
        for name, value in bound.arguments.items():
            setattr(self, name, value)

    itself = inspect.Parameter("self", inspect.Parameter.POSITIONAL_ONLY)
    with_self = [itself, *signature.parameters.values()]
    __init__.__signature__ = signature.replace(parameters=with_self)  # type: ignore[attr-defined]

    def __repr__(self: Any) -> str:
        shown = ", ".join(f"{name}={getattr(self, name)!r}" for name in fields)
        return f"{type(self).__name__}({shown})"

    def __eq__(self: Any, other: object) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return all(getattr(self, name) == getattr(other, name) for name in fields)

    own = set(vars(cls))
    added: dict[str, object] = {"__init__": __init__, "__repr__": __repr__}
    if "__eq__" not in own:
        # A class statement does this for __hash__. Setting __eq__ later does not.
        added |= {"__eq__": __eq__, "__hash__": None}
    added["__match_args__"] = tuple(fields)
    for name, value in added.items():
        if name not in own or (name == "__hash__" and vars(cls)["__hash__"] is None):
            setattr(cls, name, value)
    cls.__record_fields__ = fields  # type: ignore[attr-defined]
    return cls
