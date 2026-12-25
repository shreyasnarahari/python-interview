# The classes of a submission are known only at run time, so mypy cannot check their use.
# mypy: disable-error-code="misc, untyped-decorator, valid-type, call-arg, var-annotated"

import inspect
from collections.abc import Callable
from typing import Any, ClassVar
from unittest.mock import ANY

import pytest

from tests.class_sources import FUTURE, module_from

STYLES = pytest.mark.parametrize("first_line", ["", FUTURE], ids=["plain", "future import"])


def make_point(subject: Any) -> Any:
    @subject.record
    class Point:
        x: int
        y: int = 0
        unit: ClassVar[str] = "cm"
        note = "not annotated"

    return Point


def test_init(subject: Any) -> None:
    point = make_point(subject)
    for made in (point(1, 2), point(1, y=2), point(y=2, x=1)):
        assert (made.x, made.y) == (1, 2)
    assert point(1).y == 0
    assert (point(1).unit, point.y) == ("cm", 0)


@pytest.mark.parametrize(
    "call",
    [lambda p: p(), lambda p: p(1, 2, 3), lambda p: p(1, z=2), lambda p: p(1, x=1)],
    ids=["missing", "extra", "unknown", "twice"],
)
def test_init_refuses_wrong_arguments(subject: Any, call: Callable[[Any], object]) -> None:
    point = make_point(subject)
    assert point(1).x == 1
    with pytest.raises(TypeError):
        call(point)


def test_signature(subject: Any) -> None:
    parameters = inspect.signature(make_point(subject)).parameters
    assert list(parameters) == ["x", "y"]
    assert parameters["x"].default is inspect.Parameter.empty
    assert parameters["y"].default == 0


def test_repr_equality_and_patterns(subject: Any) -> None:
    point = make_point(subject)
    assert repr(point(1, "a")) == "Point(x=1, y='a')"
    assert point(1, 2) == point(1, 2) != point(1, 3)
    assert point(1, 2) != (1, 2)
    assert point(1, 2) == ANY
    assert point.__match_args__ == ("x", "y")


def test_records_have_no_hash(subject: Any) -> None:
    with pytest.raises(TypeError):
        hash(make_point(subject)(1, 2))


def test_equality_needs_the_same_class(subject: Any) -> None:
    @subject.record
    class Size:
        x: int
        y: int

    assert Size(1, 2) != make_point(subject)(1, 2)


def test_own_methods_stay(subject: Any) -> None:
    @subject.record
    class Point:
        x: int

        def __repr__(self) -> str:
            return f"<{self.x}>"

        def __eq__(self, other: object) -> bool:
            return isinstance(other, Point) and abs(self.x - other.x) < 2

        def __hash__(self) -> int:
            return 7

    assert repr(Point(1)) == "<1>"
    assert Point(1) == Point(2)
    assert hash(Point(1)) == 7


def test_the_class_is_not_replaced(subject: Any) -> None:
    class Base:
        def name(self) -> str:
            return "base"

    class Child(Base):
        x: int

        def name(self) -> str:
            return "child of " + super().name()

    decorated = subject.record(Child)
    assert decorated is Child
    assert decorated(1).name() == "child of base"


def test_fields_of_base_classes(subject: Any) -> None:
    class Plain:
        hidden: int = 1

    @subject.record
    class Base(Plain):
        x: int
        y: int = 0

    @subject.record
    class Child(Base):
        z: int = 5
        y: int = 9

    @subject.record
    class NothingNew(Child):
        pass

    assert repr(Child(1)) == "Child(x=1, y=9, z=5)"
    assert repr(NothingNew(1, 2, 3)) == "NothingNew(x=1, y=2, z=3)"
    assert repr(Base(1)) == "Base(x=1, y=0)"


def test_defaults_that_cannot_work(subject: Any) -> None:
    class Late:
        x: int = 0
        y: int

    with pytest.raises(TypeError, match="y"):
        subject.record(Late)

    @subject.record
    class Base:
        x: int = 0

    class Child(Base):
        z: int

    with pytest.raises(TypeError, match="z"):
        subject.record(Child)

    for default in ([], {}, set()):
        with pytest.raises(TypeError, match="items"):
            subject.record(type("Box", (), {"items": default, "__annotations__": {"items": list}}))


@STYLES
def test_class_variables_in_every_spelling(subject: Any, first_line: str) -> None:
    source = """
import typing
import typing as t
from typing import ClassVar

@record
class Point:
    x: int
    a: ClassVar[int] = 1
    b: typing.ClassVar[int] = 2
    c: "t.ClassVar[int]" = 3
    d: ClassVar = 4
    e: "ClassVariance" = 5
"""
    with module_from(first_line + source, record=subject.record) as module:
        assert repr(module.Point(0)) == "Point(x=0, e=5)"


@STYLES
def test_names_that_do_not_exist_yet(subject: Any, first_line: str) -> None:
    # Without quotes, this is possible with the future import, and on every version from 3.14.
    later = "Later" if first_line else '"Later"'
    source = f"""
@record
class Node:
    parent: "Node | None"
    other: {later}
    many: "list[Later]" = ()
"""
    with module_from(first_line + source, record=subject.record) as module:
        assert repr(module.Node(None, 1)) == "Node(parent=None, other=1, many=())"


@pytest.mark.skipif("sys.version_info < (3, 14)", reason="the class statement itself fails here")
def test_unquoted_names_that_do_not_exist_yet(subject: Any) -> None:
    source = """
from typing import ClassVar

@record
class Node:
    other: Later
    kind: ClassVar[Later] = 1
"""
    with module_from(source, record=subject.record) as module:
        assert repr(module.Node(5)) == "Node(other=5)"


@STYLES
def test_annotations_are_never_run(subject: Any, first_line: str) -> None:
    source = """
@record
class Trap:
    x: "effects.append('ran')"
"""
    effects: list[str] = []
    with module_from(first_line + source, record=subject.record, effects=effects) as module:
        assert module.Trap(1).x == 1
    assert effects == []
