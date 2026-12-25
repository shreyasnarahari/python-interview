# The classes of a submission are known only at run time, so mypy cannot check their use.
# mypy: disable-error-code="misc, untyped-decorator, valid-type, call-arg, var-annotated"

from dataclasses import dataclass
from typing import Any

import pytest


def test_functions_are_registered_unchanged(subject: Any) -> None:
    registry = subject.FunctionRegistry()

    def join(left: str, right: str) -> str:
        return left + right

    def add(left: int, right: int) -> int:
        return left + right

    assert registry.register(join) is join
    assert registry.register(add) is add
    assert registry.names == ("add", "join")
    assert registry.call("join", "a", right="b") == "ab"
    with pytest.raises(KeyError):
        registry.call("missing")
    assert subject.FunctionRegistry().names == ()


def test_a_function_name_can_be_taken_once(subject: Any) -> None:
    registry = subject.FunctionRegistry()
    registry.register(len)
    other = type("Fake", (), {"__name__": "len", "__call__": lambda self, value: "wrong"})()
    with pytest.raises(ValueError):
        registry.register(other)
    assert registry.call("len", "abc") == 3


def test_subclasses_register_themselves(subject: Any) -> None:
    before = subject.Handler.registered()

    class Upper(subject.Handler, key="upper"):
        def handle(self, text: str) -> str:
            return text.upper()

    class Louder(Upper, key="louder"):
        pass

    found = subject.Handler.registered()
    assert found["upper"] is Upper and found["louder"] is Louder
    assert found["louder"]().handle("a") == "A"
    assert "upper" not in before, "registered() must return a snapshot"
    with pytest.raises(TypeError):
        found["upper"] = Louder


@pytest.mark.parametrize("options", [{}, {"key": ""}, {"key": "  "}], ids=repr)
def test_a_key_is_required(subject: Any, options: dict[str, str]) -> None:
    before = dict(subject.Handler.registered())
    with pytest.raises(TypeError):

        class NoKey(subject.Handler, **options):
            def handle(self, text: str) -> str:
                return text

    assert dict(subject.Handler.registered()) == before


def test_a_key_is_not_inherited(subject: Any) -> None:
    class First(subject.Handler, key="first"):
        def handle(self, text: str) -> str:
            return text

    with pytest.raises(TypeError):

        class Second(First):
            pass

    assert subject.Handler.registered()["first"] is First


def test_refused_classes_leave_no_trace(subject: Any) -> None:
    with pytest.raises(TypeError):

        class NoHandle(subject.Handler, key="no-handle"):
            pass

    class Owner(subject.Handler, key="taken"):
        def handle(self, text: str) -> str:
            return text

    with pytest.raises(ValueError):

        class Thief(subject.Handler, key="taken"):
            def handle(self, text: str) -> str:
                return "stolen"

    first_owner = Owner
    with pytest.raises(ValueError):

        class Owner(subject.Handler, key="taken"):  # type: ignore[no-redef]
            """Another class that happens to have the same name."""

            def handle(self, text: str) -> str:
                return "stolen"

    found = subject.Handler.registered()
    assert "no-handle" not in found
    assert found["taken"] is first_owner


def test_abstract_classes(subject: Any) -> None:
    class Base(subject.Handler, abstract=True):
        def helper(self, text: str) -> str:
            return f"<{text}>"

    assert Base not in subject.Handler.registered().values()

    class Real(Base, key="real"):
        def handle(self, text: str) -> str:
            return self.helper(text)

    assert subject.Handler.registered()["real"]().handle("a") == "<a>"
    with pytest.raises(TypeError):

        class StillNoHandle(Base, key="still-no-handle"):
            pass

    with pytest.raises(TypeError):

        class NoKey(Base):
            def handle(self, text: str) -> str:
                return text


def test_decorators_that_create_the_class_again(subject: Any) -> None:
    @dataclass(slots=True)
    class Prefix(subject.Handler, key="prefix"):
        prefix: str = "> "

        def handle(self, text: str) -> str:
            return self.prefix + text

    found = subject.Handler.registered()["prefix"]
    assert found is Prefix, "the registry has the class that the decorator threw away"
    assert found().handle("a") == "> a"

    @dataclass(slots=True)
    class AbstractBase(subject.Handler, abstract=True):
        prefix: str = "> "

    assert AbstractBase not in subject.Handler.registered().values()


def test_other_options_are_passed_on(subject: Any) -> None:
    class Colored:
        def __init_subclass__(cls, *, color: str = "none", **options: Any) -> None:
            super().__init_subclass__(**options)
            cls.color = color  # type: ignore[attr-defined]

    class Red(subject.Handler, Colored, key="red", color="red"):
        def handle(self, text: str) -> str:
            return text

    assert Red.color == "red"
    with pytest.raises(TypeError):

        class Typo(subject.Handler, key="typo", abstrakt=True):
            def handle(self, text: str) -> str:
                return text

    assert "typo" not in subject.Handler.registered()


def test_the_weakest_tool_and_reasons(subject: Any) -> None:
    assert type(subject.Handler) is type, "this task needs no metaclass"
    assert set(subject.REASONS) == {"functions", "subclasses", "metaclass"}
    assert all(len(reason) >= 60 for reason in subject.REASONS.values())
