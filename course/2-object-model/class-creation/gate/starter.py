"""Gate: a registry for functions and one for subclasses. See brief.md."""

from collections.abc import Callable, Mapping
from typing import Any

REASONS: dict[str, str] = {}


class FunctionRegistry:
    @property
    def names(self) -> tuple[str, ...]:
        raise NotImplementedError

    def register[**P, R](self, function: Callable[P, R]) -> Callable[P, R]:
        raise NotImplementedError

    def call(self, name: str, /, *args: Any, **kwargs: Any) -> object:
        raise NotImplementedError


class Handler:
    @classmethod
    def registered(cls) -> Mapping[str, "type[Handler]"]:
        raise NotImplementedError

    def handle(self, text: str) -> str:
        raise NotImplementedError
