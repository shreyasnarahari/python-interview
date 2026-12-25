"""Two symptoms in one module.

1. "I changed the volume of my speaker, and the neighbor's got louder."
2. "The service needs more memory every hour. Old Track objects never go away. And sometimes a
   track shows the length of another one."

Setting should give every instance its own value, starting with a default. A new default for one
instance must not affect another. On the class, it returns the Setting itself.

Memo should compute a value once per *instance*, and

- never share it between two instances, even if they are equal, as dataclasses can be;
- work for instances that cannot be hashed;
- not keep an instance alive;
- on the class, return the Memo itself.

Both may be used under several names in one class, and in several classes. Find the place where
each one keeps its data, and ask who owns that place and how long it lives.
"""

from collections.abc import Callable
from typing import Any


class Setting:
    def __init__(self, default: object) -> None:
        self.value = default

    def __get__(self, instance: object | None, owner: type) -> Any:
        return self if instance is None else self.value

    def __set__(self, instance: object, value: object) -> None:
        self.value = value


class Memo:
    def __init__(self, compute: Callable[[Any], object]) -> None:
        self.compute = compute
        self.results: dict[object, object] = {}

    def __get__(self, instance: object | None, owner: type) -> Any:
        if instance is None:
            return self
        if instance not in self.results:
            self.results[instance] = self.compute(instance)
        return self.results[instance]
