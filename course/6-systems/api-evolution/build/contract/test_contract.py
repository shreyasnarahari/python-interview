import asyncio
import inspect
import sys
import warnings
from collections.abc import Callable
from types import ModuleType
from typing import Any

import pytest


def deprecated[F: Callable[..., Any]](
    subject: ModuleType, advice: str, since: str = "1", removal: str = "2"
) -> Callable[[F], F]:
    decorator: Callable[[F], F] = subject.deprecated(advice, since=since, removal=removal)
    return decorator


def renamed[F: Callable[..., Any]](
    subject: ModuleType, old: str, new: str, since: str = "1", removal: str = "2"
) -> Callable[[F], Callable[..., Any]]:
    decorator: Callable[[F], Callable[..., Any]] = subject.renamed_parameter(
        old, new, since=since, removal=removal
    )
    return decorator


def warned(action: Callable[[], Any]) -> tuple[Any, list[warnings.WarningMessage]]:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        result = action()
    return result, caught


def here() -> int:
    return sys._getframe(1).f_lineno


def old_function(subject: ModuleType) -> Any:
    @deprecated(subject, "use load() instead", "1.4", "2.0")
    def load_file(name: str, size: int = 3) -> str:
        """Load a file."""
        if not name:
            raise KeyError(size)
        return name * size

    return load_file


def test_one_warning_for_each_call(subject: ModuleType) -> None:
    load_file, caught = warned(lambda: old_function(subject))
    assert caught == [], "defining a function is not using it"
    result, caught = warned(lambda: load_file("a", size=2) + load_file("b"))
    assert result == "aabbb"
    assert [item.category for item in caught] == [DeprecationWarning] * 2
    text = str(caught[0].message)
    assert all(part in text for part in ("load_file", "use load() instead", "1.4", "2.0")), text


def test_the_warning_points_to_the_caller(subject: ModuleType) -> None:
    load_file = old_function(subject)

    def client() -> int:
        load_file("a")
        return here() - 1

    line, [warning] = warned(client)
    assert (warning.filename, warning.lineno) == (__file__, line)


def test_everything_else_stays(subject: ModuleType) -> None:
    load_file = old_function(subject)
    assert load_file.__name__ == "load_file"
    assert load_file.__doc__ == "Load a file."
    assert str(inspect.signature(load_file)) == "(name: str, size: int = 3) -> str"
    with pytest.raises(KeyError, match="5"), pytest.warns(DeprecationWarning):
        load_file("", 5)
    assert "use load() instead" in load_file.__deprecated__
    assert "2.0" in load_file.__deprecated__


def test_the_warning_comes_first(subject: ModuleType) -> None:
    calls = []

    @deprecated(subject, "no reason")
    def delete_everything() -> None:
        calls.append(1)

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        with pytest.raises(DeprecationWarning):
            delete_everything()
    assert calls == []


def test_methods(subject: ModuleType) -> None:
    class Store:
        @deprecated(subject, "use get()")
        def fetch(self, key: str) -> tuple[object, str]:
            return self, key

        @classmethod
        @deprecated(subject, "use Store()")
        def create(cls) -> "Store":
            return cls()

        @staticmethod
        @deprecated(subject, "use str.lower")
        def normal(key: str) -> str:
            return key.lower()

    store = Store()
    assert warned(lambda: store.fetch("a"))[0] == (store, "a")
    created, caught = warned(Store.create)
    assert type(created) is Store and len(caught) == 1
    assert warned(lambda: store.normal("ABC"))[0] == "abc"


def test_async_functions(subject: ModuleType) -> None:
    @deprecated(subject, "use receive()")
    async def fetch(value: int) -> int:
        await asyncio.sleep(0)
        return value

    @renamed(subject, "val", "value")
    async def send(value: int) -> int:
        await asyncio.sleep(0)
        return value

    assert inspect.iscoroutinefunction(fetch) and inspect.iscoroutinefunction(send)

    async def client() -> tuple[int, int, int]:
        first = await fetch(1)
        second = await send(val=2)
        return first, second, here() - 1

    (first, second, line), caught = warned(lambda: asyncio.run(client()))
    assert (first, second) == (1, 2)
    assert [(item.filename, item.lineno) for item in caught] == [
        (__file__, line - 1),
        (__file__, line),
    ]


def draw(subject: ModuleType) -> Any:
    @renamed(subject, "colour", "color", "1.4", "2.0")
    def draw(shape: str, color: str = "black", **options: int) -> str:
        """Draw a shape."""
        return f"{color} {shape} {options}"

    return draw


def test_the_old_name_still_works(subject: ModuleType) -> None:
    function = draw(subject)

    def client() -> int:
        assert function("box", colour="red", width=2) == "red box {'width': 2}"
        return here() - 1

    line, [warning] = warned(client)
    assert (warning.category, warning.lineno) == (DeprecationWarning, line)
    assert warning.filename == __file__
    text = str(warning.message)
    assert all(part in text for part in ("colour", "color'", "1.4", "2.0")), text


def test_new_calls_are_quiet(subject: ModuleType) -> None:
    function = draw(subject)
    result, caught = warned(
        lambda: [function("box"), function("box", "red"), function("box", color="red")]
    )
    assert result == ["black box {}", "red box {}", "red box {}"]
    assert caught == []
    assert function.__name__ == "draw" and function.__doc__ == "Draw a shape."
    assert list(inspect.signature(function).parameters) == ["shape", "color", "options"]


def test_an_argument_given_twice(subject: ModuleType) -> None:
    function = draw(subject)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with pytest.raises(TypeError, match="color"):
            function("box", color="red", colour="blue")
        with pytest.raises(TypeError, match="color"):
            function("box", "red", colour="blue")


def test_a_mistake_of_the_library(subject: ModuleType) -> None:
    with pytest.raises(TypeError, match="size"):

        @renamed(subject, "sizes", "size")
        def resize(width: int) -> int:
            return width
