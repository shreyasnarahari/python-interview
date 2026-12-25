# rejected by: test_memo_is_not_shared_between_equal_instances
# rejected by: test_memo_works_without_a_hash
from collections.abc import Callable
from typing import Any
from weakref import WeakKeyDictionary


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
        self.results: WeakKeyDictionary[Any, object] = WeakKeyDictionary()

    def __set_name__(self, owner: type, name: str) -> None:
        self.name = name

    def __get__(self, instance: object | None, owner: type) -> Any:
        if instance is None:
            return self
        if instance not in self.results:
            self.results[instance] = self.compute(instance)
        return self.results[instance]
