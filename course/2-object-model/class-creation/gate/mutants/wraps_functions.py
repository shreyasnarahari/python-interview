# rejected by: test_functions_are_registered_unchanged
from collections.abc import Callable, Mapping
from functools import wraps
from types import MappingProxyType
from typing import Any, ClassVar

REASONS = {
    "functions": (
        "A decorator method is enough: it stores the function and returns it unchanged. A wrapper "
        "or a global registry would add behavior that nobody asked for."
    ),
    "subclasses": (
        "__init_subclass__ runs for every subclass without extra syntax. The cost: importing a "
        "module now changes a registry, and the reader of the subclass does not see where."
    ),
    "metaclass": (
        "I would need control before or during the creation of the class, such as a special "
        "namespace from __prepare__, or behavior of the class object itself, such as len(cls)."
    ),
}


class FunctionRegistry:
    def __init__(self) -> None:
        self._functions: dict[str, Callable[..., object]] = {}

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._functions))

    def register[**P, R](self, function: Callable[P, R]) -> Callable[P, R]:
        name = function.__name__
        if name in self._functions:
            raise ValueError(f"there is already a function called {name!r}")
        self._functions[name] = function
        return wraps(function)(lambda *args, **kwargs: function(*args, **kwargs))

    def call(self, name: str, /, *args: Any, **kwargs: Any) -> object:
        return self._functions[name](*args, **kwargs)


class Handler:
    _registry: ClassVar[dict[str, "type[Handler]"]] = {}
    _key: ClassVar[str | None] = None
    _abstract: ClassVar[bool] = False

    def __init_subclass__(
        cls, *, key: str | None = None, abstract: bool = False, **options: Any
    ) -> None:
        super().__init_subclass__(**options)
        # A class that a decorator creates again has our two attributes in its own namespace.
        is_copy = "_key" in vars(cls)
        if is_copy:
            key, abstract = vars(cls)["_key"], vars(cls)["_abstract"]
        cls._key, cls._abstract = key, abstract
        if abstract:
            return
        if key is None or not key.strip():
            raise TypeError(f"{cls.__name__} needs a key")
        if cls.handle is Handler.handle:
            raise TypeError(f"{cls.__name__} must define handle()")
        taken = Handler._registry.get(key)
        if taken is not None and not (is_copy and taken.__name__ == cls.__name__):
            raise ValueError(f"the key {key!r} belongs to {taken.__name__}")
        Handler._registry[key] = cls

    @classmethod
    def registered(cls) -> Mapping[str, "type[Handler]"]:
        return MappingProxyType(dict(Handler._registry))

    def handle(self, text: str) -> str:
        raise NotImplementedError
