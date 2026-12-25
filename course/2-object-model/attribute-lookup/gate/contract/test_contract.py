from types import ModuleType
from typing import Any

import pytest
from hypothesis import HealthCheck, given, settings

from tests.attribute_cases import KINDS, build_class, hierarchies, outcome, shortcuts


def agree(subject: ModuleType, cls: Any) -> None:
    """The submission and the interpreter must do the same for cls.x."""
    assert outcome(lambda: subject.class_lookup(cls, "x")) == outcome(lambda: cls.x)


def test_python_does_not_do_the_work(subject: ModuleType) -> None:
    assert subject.class_lookup(type("Simple", (), {"x": 1}), "x") == 1
    assert shortcuts(str(subject.__file__)) == set()


@pytest.mark.parametrize("kind", KINDS)
def test_found_on_the_class(subject: ModuleType, kind: str) -> None:
    base = type("Base", (), {"x": KINDS[kind]("Base")})
    agree(subject, base)
    agree(subject, type("Child", (base,), {}))


@pytest.mark.parametrize("kind", KINDS)
def test_found_on_the_metaclass(subject: ModuleType, kind: str) -> None:
    meta: Any = type("Meta", (type,), {"x": KINDS[kind]("Meta")})
    agree(subject, meta("Example", (), {}))


@pytest.mark.parametrize("on_class", KINDS)
@pytest.mark.parametrize("on_meta", KINDS)
def test_found_on_both(subject: ModuleType, on_meta: str, on_class: str) -> None:
    meta: Any = type("Meta", (type,), {"x": KINDS[on_meta]("Meta")})
    agree(subject, meta("Example", (), {"x": KINDS[on_class]("Example")}))


def test_the_last_resort(subject: ModuleType) -> None:
    class Meta(type):
        def __getattr__(cls, name: str) -> str:
            return f"{cls.__name__} has no {name}"

    class WithMeta(metaclass=Meta):
        pass

    class Plain:
        def __getattr__(self, name: str) -> str:
            return "only for instances"

    assert subject.class_lookup(WithMeta, "x") == "WithMeta has no x"
    with pytest.raises(AttributeError, match="x"):
        subject.class_lookup(Plain, "x")


@settings(
    max_examples=400,
    derandomize=True,
    database=None,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(classes=hierarchies, metaclasses=hierarchies)
def test_random_classes(subject: ModuleType, classes: Any, metaclasses: Any) -> None:
    meta = build_class(metaclasses, "M", type)
    agree(subject, build_class(classes, "C", object, metaclass=meta))
