from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("starter.py"))


def test_decorator_registration_preserves_function() -> None:
    registry = starter.FunctionRegistry()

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
    class Upper(starter.Handler):
        key = "lab-upper"

        def handle(self, text: str) -> str:
            return text.upper()

    registered = starter.Handler.registered()
    assert registered["lab-upper"] is Upper
    assert registered["lab-upper"]().handle("Ada") == "ADA"
    with pytest.raises(TypeError):
        registered["lab-upper"] = Upper

    with pytest.raises(ValueError, match="duplicate handler key"):

        class Duplicate(starter.Handler):
            key = "lab-upper"

            def handle(self, text: str) -> str:
                return text

    assert starter.Handler.registered()["lab-upper"] is Upper


def test_invalid_subclasses_are_not_registered() -> None:
    with pytest.raises(TypeError, match="non-empty key"):

        class MissingKey(starter.Handler):
            def handle(self, text: str) -> str:
                return text

    with pytest.raises(TypeError, match="override handle"):

        class MissingHandle(starter.Handler):
            key = "lab-missing-handle"

    assert "lab-missing-handle" not in starter.Handler.registered()
