from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

import pytest

from tests.static_typing import mypy_report, ways_around_typing

USAGE = """\
from collections.abc import Callable
from dataclasses import dataclass
from typing import assert_type

from submission import EventBus


@dataclass
class Event:
    at: float


@dataclass
class UserCreated(Event):
    name: str


@dataclass
class UserDeleted(Event):
    user_id: int


def greet(event: UserCreated) -> None: ...
def clean_up(event: UserDeleted) -> None: ...
def log(event: Event) -> None: ...
def count(event: object) -> None: ...
def too_much(event: UserCreated, other: int) -> None: ...


bus = EventBus()
stop = bus.subscribe(UserCreated, greet)
assert_type(stop, Callable[[], None])
stop()
bus.subscribe(UserCreated, log)
bus.subscribe(UserCreated, count)
bus.subscribe(Event, log)
bus.subscribe(UserCreated, lambda event: print(event.name))
assert_type(bus.publish(UserCreated(1.0, "ada")), int)

bus.subscribe(UserCreated, clean_up)  # rejected
bus.subscribe(Event, greet)  # rejected
bus.subscribe(UserCreated, too_much)  # rejected
bus.subscribe("UserCreated", greet)  # rejected
bus.subscribe(UserCreated, lambda event: print(event.user_id))  # rejected


@bus.on(UserCreated)
def welcome(event: UserCreated) -> None: ...


@bus.on(UserCreated)
def remember(event: Event) -> None: ...


@bus.on(UserCreated)  # rejected
def forget(event: UserDeleted) -> None: ...


welcome(UserCreated(1.0, "ada"))
welcome(UserDeleted(1.0, 7))  # rejected
"""


@dataclass
class Event:
    pass


@dataclass
class Created(Event):
    name: str = "ada"


@dataclass
class Deleted(Event):
    pass


class InjectedError(Exception):
    """Raised by a test; no submission can raise it by accident."""


def test_handlers_get_their_events_in_order(subject: ModuleType) -> None:
    bus, calls = subject.EventBus(), list[str]()
    bus.subscribe(Event, lambda event: calls.append(f"event {type(event).__name__}"))
    bus.subscribe(Created, lambda event: calls.append(f"created {event.name}"))
    bus.subscribe(object, lambda event: calls.append("anything"))
    assert bus.publish(Created()) == 3
    assert calls == ["event Created", "created ada", "anything"]
    assert bus.publish(Deleted()) == 2
    assert bus.publish("text") == 1
    assert subject.EventBus().publish(Created()) == 0


def test_each_subscription_ends_on_its_own(subject: ModuleType) -> None:
    bus, calls = subject.EventBus(), list[object]()
    first = bus.subscribe(Created, calls.append)
    bus.subscribe(Created, calls.append)
    first()
    first()
    assert bus.publish(Created()) == 1
    assert len(calls) == 1


def test_decorator(subject: ModuleType) -> None:
    bus, calls = subject.EventBus(), list[str]()

    def handler(event: Created) -> None:
        calls.append(event.name)

    decorated: Callable[[Created], None] = bus.on(Created)(handler)
    decorated(Created("direct"))
    assert bus.publish(Created("published")) == 1
    assert calls == ["direct", "published"]


def test_changes_during_publish(subject: ModuleType) -> None:
    bus, calls = subject.EventBus(), list[str]()

    def once(_: object) -> None:
        calls.append("once")
        stop()
        bus.subscribe(Created, lambda _: calls.append("new"))

    stop = bus.subscribe(Created, once)
    bus.subscribe(Created, lambda _: calls.append("other"))
    assert bus.publish(Created()) == 2
    assert calls == ["once", "other"]
    assert bus.publish(Created()) == 2
    assert calls == ["once", "other", "other", "new"]


def test_errors_reach_the_caller(subject: ModuleType) -> None:
    def fail(_: object) -> None:
        raise InjectedError

    bus = subject.EventBus()
    bus.subscribe(Created, fail)
    with pytest.raises(InjectedError):
        bus.publish(Created())


@pytest.mark.timeout(60)
def test_the_checker_knows_what_fits(
    subject: ModuleType, subject_path: Path, tmp_path: Path
) -> None:
    pytest.importorskip("mypy")
    assert mypy_report(subject_path, USAGE, tmp_path) == []
    assert ways_around_typing(subject_path) == set()
