# rejected by: test_setting_is_not_shared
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
        self.default = value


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
