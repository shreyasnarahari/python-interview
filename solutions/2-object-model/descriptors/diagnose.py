"""Reference for descriptors/diagnose.

Cause of both: the data of the instances is kept in the descriptor. There is one descriptor per
class, and it lives as long as the class.

1. Setting has one value for all instances.
2. Memo has one dictionary for all instances. It holds a strong reference to each key, so no
   instance is ever freed. And it finds keys by equality, so equal instances share a result.

The instance dictionary has the right owner and the right lifetime. A WeakKeyDictionary would fix
the memory, but still compares by equality and needs hashable instances. Using id(instance) as
the key is worse: after an object is gone, a new one can get the same id and find the old result.
"""

from collections.abc import Callable
from typing import Any


class Setting:
    def __init__(self, default: object) -> None:
        self.default = default
        self.name = ""

    def __set_name__(self, owner: type, name: str) -> None:
        self.name = name

    def __get__(self, instance: object | None, owner: type) -> Any:
        return self if instance is None else instance.__dict__.get(self.name, self.default)

    def __set__(self, instance: object, value: object) -> None:
        instance.__dict__[self.name] = value


class Memo:
    def __init__(self, compute: Callable[[Any], object]) -> None:
        self.compute = compute
        self.name = ""

    def __set_name__(self, owner: type, name: str) -> None:
        self.name = name

    def __get__(self, instance: object | None, owner: type) -> Any:
        if instance is None:
            return self
        # No __set__, so from now on Python finds the entry before it finds this descriptor.
        value = instance.__dict__[self.name] = self.compute(instance)
        return value
