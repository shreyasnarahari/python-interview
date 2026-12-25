"""Two symptoms after an upgrade and a refactoring.

1. "Since Python 3.14, the settings page is empty. There is no error."
2. "Nobody may mention a class that is defined further down. The program stops at the import."

settings() is a class decorator that collects the options of a program from annotations:

    @settings
    class Server:
        port: int = 80
        backup: "Server | None" = None

- names_of(cls) returns the names that are annotated in the class itself, in their order. Those
  of base classes are not included. A class without annotations has none.
- type_of(cls, name) returns the type of an option when somebody asks for it. It raises KeyError
  for a name that is not in names_of(cls).
- Decorating a class never evaluates an annotation. If a name in it is still missing when
  type_of() is called, that call raises NameError.
- All of this is the same on Python 3.12 to 3.15, with quotes, without quotes, and with
  "from __future__ import annotations".

Before you change anything, print vars(cls).keys() for an annotated class on 3.13 and on 3.14.
"""

from typing import get_type_hints


def settings[T](cls: type[T]) -> type[T]:
    names = vars(cls).get("__annotations__", {})
    cls.__settings__ = {  # type: ignore[attr-defined]
        name: kind for name, kind in get_type_hints(cls).items() if name in names
    }
    return cls


def names_of(cls: type) -> tuple[str, ...]:
    return tuple(vars(cls)["__settings__"])


def type_of(cls: type, name: str) -> object:
    return vars(cls)["__settings__"][name]
