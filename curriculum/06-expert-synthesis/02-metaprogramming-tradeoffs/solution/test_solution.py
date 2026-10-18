from pathlib import Path

import pytest

from tests.helpers import load_module

solution = load_module(Path(__file__).with_name("solution.py"))


def test_decorator_registration_preserves_function() -> None:
    registry = solution.FunctionRegistry()

    def join(left: str, right: str) -> str:
        return left + right

    assert registry.register(join) is join
    assert registry.names == ("join",)
    assert registry.call("join", "a", right="b") == "ab"

    def other() -> None:
        return None

    other.__name__ = "join"
    with pytest.raises(ValueError, match="duplicate function"):
        registry.register(other)
    with pytest.raises(KeyError, match="unknown function"):
        registry.call("missing")


def test_subclass_registration_validation_and_behavior() -> None:
    class Upper(solution.Handler):
        key = "solution-upper"

        def handle(self, text: str) -> str:
            return text.upper()

    registered = solution.Handler.registered()
    assert registered["solution-upper"] is Upper
    assert registered["solution-upper"]().handle("Ada") == "ADA"
    with pytest.raises(TypeError):
        registered["solution-upper"] = Upper

    with pytest.raises(ValueError, match="duplicate handler key"):

        class Duplicate(solution.Handler):
            key = "solution-upper"

            def handle(self, text: str) -> str:
                return text

    assert solution.Handler.registered()["solution-upper"] is Upper


def test_invalid_subclasses_are_not_registered() -> None:
    with pytest.raises(TypeError, match="non-empty key"):

        class MissingKey(solution.Handler):
            def handle(self, text: str) -> str:
                return text

    with pytest.raises(TypeError, match="override handle"):

        class MissingHandle(solution.Handler):
            key = "solution-missing-handle"

    assert "solution-missing-handle" not in solution.Handler.registered()
