from __future__ import annotations

from collections.abc import Callable, Mapping
from types import MappingProxyType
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
        name = function.__name__
        if name in self._functions:
            raise ValueError(f"duplicate function: {name}")
        self._functions[name] = function
        return function

    def call(self, name: str, /, *args: object, **kwargs: object) -> object:
        try:
            function = self._functions[name]
        except KeyError:
            raise KeyError(f"unknown function: {name}") from None
        return function(*args, **kwargs)


class Handler:
    key: ClassVar[str | None] = None
    _registry: ClassVar[dict[str, type[Handler]]] = {}

    def __init_subclass__(cls) -> None:
        super().__init_subclass__()
        key = cls.__dict__.get("key")
        if not isinstance(key, str) or not key.strip():
            raise TypeError("handler subclass must define a non-empty key")
        if cls.handle is Handler.handle:
            raise TypeError("handler subclass must override handle")
        if key in Handler._registry:
            raise ValueError(f"duplicate handler key: {key}")
        Handler._registry[key] = cls

    @classmethod
    def registered(cls) -> Mapping[str, type[Handler]]:
        return MappingProxyType(dict(Handler._registry))

    def handle(self, text: str) -> str:
        raise NotImplementedError
