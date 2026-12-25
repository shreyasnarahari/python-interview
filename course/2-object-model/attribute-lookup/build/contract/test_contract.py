from types import ModuleType
from typing import Any

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from tests.attribute_cases import KINDS, build_class, hierarchies, outcome, shortcuts


def agree(subject: ModuleType, obj: Any) -> None:
    """The submission and the interpreter must do the same for obj.x."""
    assert outcome(lambda: subject.lookup(obj, "x")) == outcome(lambda: obj.x)


def test_python_does_not_do_the_work(subject: ModuleType) -> None:
    class Simple:
        x = 1

    assert subject.lookup(Simple(), "x") == 1
    assert shortcuts(str(subject.__file__)) == set()


@pytest.mark.parametrize("in_instance", [False, True], ids=["class only", "also in instance"])
@pytest.mark.parametrize("kind", KINDS)
def test_each_kind_of_attribute(subject: ModuleType, kind: str, in_instance: bool) -> None:
    obj = type("Example", (), {"x": KINDS[kind]("Example")})()
    if in_instance:
        obj.__dict__["x"] = "value of the instance"
    agree(subject, obj)


def test_the_nearest_class_wins(subject: ModuleType) -> None:
    class Base:
        x: object = "base"
        y = "only in base"

    class Left(Base):
        pass

    class Right(Base):
        x = "right"

    class Bottom(Left, Right):
        pass

    assert subject.lookup(Bottom(), "x") == "right"
    assert subject.lookup(Bottom(), "y") == "only in base"


def test_the_last_resort(subject: ModuleType) -> None:
    class Base:
        def __getattr__(self, name: str) -> str:
            return f"made up {name}"

    class Child(Base):
        x = "real"

    assert subject.lookup(Child(), "x") == "real"
    assert subject.lookup(Child(), "z") == "made up z"


def test_missing_attribute(subject: ModuleType) -> None:
    class Empty:
        pass

    with pytest.raises(AttributeError, match="x"):
        subject.lookup(Empty(), "x")


def test_hooks_on_the_attribute_itself_do_not_count(subject: ModuleType) -> None:
    class Impostor:
        def __init__(self) -> None:
            self.__get__ = lambda *_: "wrong"
            self.__set__ = lambda *_: None

    impostor = Impostor()
    obj = type("Example", (), {"x": impostor})()
    assert subject.lookup(obj, "x") is impostor
    obj.__dict__["x"] = "value of the instance"
    assert subject.lookup(obj, "x") == "value of the instance"


@settings(
    max_examples=300,
    derandomize=True,
    database=None,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(shape=hierarchies, in_instance=st.booleans())
def test_random_classes(subject: ModuleType, shape: Any, in_instance: bool) -> None:
    obj = build_class(shape, "C", object)()
    if in_instance:
        obj.__dict__["x"] = "value of the instance"
    agree(subject, obj)
