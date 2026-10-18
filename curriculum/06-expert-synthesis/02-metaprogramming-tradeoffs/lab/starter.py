from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import ClassVar, ParamSpec, TypeVar

P = ParamSpec("P")
R = TypeVar("R")


class FunctionRegistry:
    def __init__(self) -> None:
        self._functions: dict[str, Callable[..., object]] = {}

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._functions))

    def register(self, function: Callable[P, R]) -> Callable[P, R]:
        """Register and return the original function, rejecting duplicate names."""
        raise NotImplementedError

    def call(self, name: str, /, *args: object, **kwargs: object) -> object:
        raise NotImplementedError


class Handler:
    key: ClassVar[str | None] = None
    _registry: ClassVar[dict[str, type[Handler]]] = {}

    def __init_subclass__(cls) -> None:
        """Validate a key and handle override, then register the subclass atomically."""
        raise NotImplementedError

    @classmethod
    def registered(cls) -> Mapping[str, type[Handler]]:
        raise NotImplementedError

    def handle(self, text: str) -> str:
        raise NotImplementedError
