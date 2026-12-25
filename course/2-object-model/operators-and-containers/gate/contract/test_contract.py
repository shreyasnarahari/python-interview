import copy
import operator
from collections.abc import Callable
from types import ModuleType
from typing import Any

import pytest
from hypothesis import HealthCheck, example, given, settings
from hypothesis import strategies as st

from tests.concurrency import in_thread

numbers = st.integers(-6, 6)
limits = st.tuples(numbers, numbers)
laws = settings(
    max_examples=300,
    derandomize=True,
    database=None,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)


def as_set(pair: tuple[int, int]) -> set[int]:
    return set(range(*pair))


class Friendly:
    """Knows how to deal with everything, if it is asked."""

    def __eq__(self, other: object) -> bool:
        return True

    __hash__ = object.__hash__

    def answer(self, other: object) -> str:
        return "asked the other side"

    __rand__ = __lt__ = __le__ = __gt__ = __ge__ = answer


@laws
@given(a=limits, b=limits)
@example(a=(5, 5), b=(9, 2))
def test_equality_and_hash(subject: ModuleType, a: Any, b: Any) -> None:
    left, right = subject.Span(*a), subject.Span(*b)
    assert (left == right) is (as_set(a) == as_set(b))
    assert (left != right) is (as_set(a) != as_set(b))
    if left == right:
        assert hash(left) == hash(right)


@laws
@given(a=limits, b=limits)
@example(a=(0, 2), b=(5, 7))
@example(a=(4, 4), b=(0, 1))
def test_order_is_containment(subject: ModuleType, a: Any, b: Any) -> None:
    left, right = subject.Span(*a), subject.Span(*b)
    for compare in (operator.le, operator.lt, operator.ge, operator.gt):
        assert compare(left, right) is compare(as_set(a), as_set(b)), compare.__name__


@laws
@given(a=limits, b=limits)
def test_intersection(subject: ModuleType, a: Any, b: Any) -> None:
    result = subject.Span(*a) & subject.Span(*b)
    assert type(result) is subject.Span
    assert set(result) == as_set(a) & as_set(b)


@laws
@given(a=limits, number=st.integers(-8, 8))
def test_membership_size_and_iteration(subject: ModuleType, a: Any, number: int) -> None:
    span = subject.Span(*a)
    assert (number in span) is (number in as_set(a))
    assert (float(number) in span) is (number in as_set(a))
    assert (number + 0.5) not in span
    assert len(span) == len(as_set(a))
    assert bool(span) is bool(as_set(a))
    assert list(span) == list(range(*a))


@laws
@given(a=limits, index=st.integers(-14, 14))
def test_positions(subject: ModuleType, a: Any, index: int) -> None:
    span, model = subject.Span(*a), list(range(*a))
    if -len(model) <= index < len(model):
        assert span[index] == model[index]
    else:
        with pytest.raises(IndexError):
            span[index]


edges = st.none() | st.integers(-14, 14)


@laws
@given(a=limits, start=edges, stop=edges, step=st.sampled_from([None, 1]))
def test_slices(subject: ModuleType, a: Any, start: Any, stop: Any, step: Any) -> None:
    part = subject.Span(*a)[start:stop:step]
    assert type(part) is subject.Span
    assert list(part) == list(range(*a))[start:stop:step]


def test_slices_with_another_step(subject: ModuleType) -> None:
    for step in (2, -1):
        with pytest.raises(ValueError):
            subject.Span(0, 9)[::step]


def test_a_span_is_a_value(subject: ModuleType) -> None:
    span = subject.Span(9, 2)
    assert (span.start, span.stop) == (9, 2)
    for name in ("start", "stop"):
        with pytest.raises(AttributeError):
            setattr(span, name, 0)


def test_other_types(subject: ModuleType) -> None:
    span, friend = subject.Span(0, 3), Friendly()
    assert span == friend
    assert span != range(0, 3) and span != {0, 1, 2}
    for operation in (operator.and_, operator.lt, operator.le, operator.gt, operator.ge):
        assert operation(span, friend) == "asked the other side"
        with pytest.raises(TypeError):
            operation(span, 5)
    for stranger in ("1", None, [1], (0, 3)):
        assert stranger not in span


def test_patterns_and_copies(subject: ModuleType) -> None:
    span = subject.Span(1, 5)
    match span:
        case subject.Span(1, stop):
            assert stop == 5
        case _:
            pytest.fail("Span(start, stop) did not match")
    changed = span.__replace__(stop=9)
    assert (changed.start, changed.stop, span.stop) == (1, 9, 5)
    if hasattr(copy, "replace"):
        assert copy.replace(span, start=0) == subject.Span(0, 5)


def test_huge_spans_answer_at_once(subject: ModuleType) -> None:
    huge = subject.Span(0, 10**15)
    questions: list[tuple[Callable[[], object], object]] = [
        (lambda: 10**14 in huge, True),
        (lambda: -1 in huge, False),
        (lambda: len(huge), 10**15),
        (lambda: huge[-1], 10**15 - 1),
        (lambda: huge[5:-5] == subject.Span(5, 10**15 - 5), True),
        (lambda: huge[1:] < huge, True),
        (lambda: huge & subject.Span(-5, 5) == subject.Span(0, 5), True),
        (lambda: hash(huge) == hash(subject.Span(0, 10**15)), True),
    ]
    for ask, expected in questions:
        assert in_thread(ask).result(timeout=1) == expected
