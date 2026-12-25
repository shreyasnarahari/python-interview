# The with blocks in these tests may or may not raise, which mypy cannot know.
# mypy: disable-error-code="unreachable"

from collections.abc import Callable
from types import ModuleType
from typing import Any

import pytest


class Stop(BaseException):
    """Like KeyboardInterrupt, but an escaped one does not end the whole test run."""


class InjectedError(Exception):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self.name = name


class Manager:
    """Record what happens. "leave" decides what __exit__ does with the error it gets."""

    def __init__(
        self, name: str, log: list[str], leave: Callable[[BaseException | None], Any] | None = None
    ) -> None:
        self.name, self.log, self.leave = name, log, leave
        self.got: Any = "not left"

    def __enter__(self) -> str:
        self.log.append(f"enter {self.name}")
        return f"value of {self.name}"

    def __exit__(self, kind: Any, error: Any, traceback: Any) -> Any:
        self.log.append(f"leave {self.name}")
        self.got = error
        assert (kind, traceback) == (type(error), error.__traceback__) if error else (None, None)
        return self.leave(error) if self.leave else None


def throw(error: BaseException) -> Any:
    raise error


def test_reverse_order(subject: ModuleType) -> None:
    log: list[str] = []
    with subject.Scope() as scope:
        assert scope.enter(Manager("a", log)) == "value of a"
        scope.defer(log.append, "deferred")
        scope.enter(Manager("b", log))
        log.append("block")
    assert log == ["enter a", "enter b", "block", "leave b", "deferred", "leave a"]


def test_arguments_of_deferred_functions(subject: ModuleType) -> None:
    calls: list[Any] = []

    def note(*args: Any, **kwargs: Any) -> bool:
        calls.append((args, kwargs))
        return True

    with pytest.raises(InjectedError):  # returning True does not suppress anything
        with subject.Scope() as scope:
            scope.defer(note, 1, two=2)
            raise InjectedError("block")
    assert calls == [((1,), {"two": 2})]


def test_cleanups_can_register_cleanups(subject: ModuleType) -> None:
    log: list[str] = []
    with subject.Scope() as scope:
        scope.defer(log.append, "first registered")
        scope.defer(lambda: scope.defer(log.append, "from a cleanup"))
    assert log == ["from a cleanup", "first registered"]


def test_failing_enter(subject: ModuleType) -> None:
    class Broken(Manager):
        def __enter__(self) -> str:
            raise InjectedError("enter")

    log: list[str] = []
    broken = Broken("b", log)
    with pytest.raises(InjectedError):
        with subject.Scope() as scope:
            scope.enter(Manager("a", log))
            scope.enter(broken)
    assert log == ["enter a", "leave a"]
    assert broken.got == "not left"


@pytest.mark.parametrize("where", ["block", "cleanup"])
def test_a_single_error_is_raised_as_it_is(subject: ModuleType, where: str) -> None:
    log: list[str] = []
    error = InjectedError(where)
    first = Manager("first", log)
    with pytest.raises(InjectedError) as caught:
        with subject.Scope() as scope:
            scope.enter(first)
            if where == "block":
                raise error
            scope.defer(throw, error)
    assert caught.value is error
    assert first.got is error


def test_several_errors_make_a_group(subject: ModuleType) -> None:
    log: list[str] = []
    errors = [InjectedError(name) for name in ("block", "one", "two")]
    outer = Manager("outer", log)
    with pytest.raises(ExceptionGroup) as caught:
        with subject.Scope() as scope:
            scope.enter(outer)
            scope.defer(throw, errors[2])
            scope.defer(log.append, "still runs")
            scope.defer(throw, errors[1])
            raise errors[0]
    assert caught.value.exceptions == tuple(errors)
    assert outer.got.exceptions == tuple(errors)
    assert log == ["enter outer", "still runs", "leave outer"]


def test_errors_that_are_not_exceptions(subject: ModuleType) -> None:
    log: list[str] = []
    interrupt = Stop()
    with pytest.raises(Stop) as single:
        with subject.Scope() as scope:
            scope.defer(log.append, "runs")
            scope.defer(throw, interrupt)
    assert single.value is interrupt and log == ["runs"]

    error = InjectedError("block")
    with pytest.raises(BaseExceptionGroup) as caught:
        with subject.Scope() as scope:
            scope.defer(throw, interrupt)
            raise error
    assert not isinstance(caught.value, ExceptionGroup)
    assert caught.value.exceptions == (error, interrupt)


def test_a_manager_can_deal_with_everything_so_far(subject: ModuleType) -> None:
    log: list[str] = []
    outer = Manager("outer", log)
    with subject.Scope() as scope:
        scope.enter(outer)
        scope.enter(Manager("suppresses", log, lambda error: "something true"))
        scope.defer(throw, InjectedError("cleanup"))
        raise InjectedError("block")
    assert outer.got is None

    later = InjectedError("later")
    with pytest.raises(InjectedError) as caught:
        with subject.Scope() as scope:
            scope.defer(throw, later)
            scope.enter(Manager("suppresses", log, lambda error: True))
            raise InjectedError("block")
    assert caught.value is later


def test_raising_the_given_error_again(subject: ModuleType) -> None:
    log: list[str] = []
    error = InjectedError("block")
    with pytest.raises(InjectedError) as caught:
        with subject.Scope() as scope:
            scope.enter(Manager("a", log, lambda given: throw(given) if given else None))
            scope.enter(Manager("b", log, lambda given: throw(given) if given else None))
            raise error
    assert caught.value is error

    with pytest.raises(ExceptionGroup) as group:
        with subject.Scope() as scope:
            scope.enter(Manager("a", log, lambda given: throw(given) if given else None))
            scope.defer(throw, InjectedError("cleanup"))
            raise error
    assert [getattr(e, "name", None) for e in group.value.exceptions] == ["block", "cleanup"]
