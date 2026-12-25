# rejected by: test_memo_does_not_confuse_old_and_new_instances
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
        self.results: dict[int, object] = {}

    def __set_name__(self, owner: type, name: str) -> None:
        self.name = name

    def __get__(self, instance: object | None, owner: type) -> Any:
        if instance is None:
            return self
        if id(instance) not in self.results:
            self.results[id(instance)] = self.compute(instance)
        return self.results[id(instance)]
