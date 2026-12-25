from types import ModuleType
from typing import Any


def test_each_class_has_its_own_events(subject: ModuleType) -> None:
    assert tuple(subject.Email.handles) == ("sent", "bounced")
    assert tuple(subject.Sms.handles) == ("sent", "delivered")
    assert tuple(subject.Handler.handles) == ()


def test_events_are_inherited(subject: ModuleType) -> None:
    class Child(subject.Sms, events=("read", "sent")):  # type: ignore[misc,name-defined,call-arg]
        pass

    class Both(subject.Email, Child, events=("closed",)):  # type: ignore[misc,name-defined,call-arg]
        pass

    assert Child.handles == ("sent", "delivered", "read")
    assert Both.handles == ("sent", "delivered", "read", "bounced", "closed")
    assert subject.Sms.handles == ("sent", "delivered")
    assert subject.Handler.classes[:2] == [subject.Email, subject.Sms]
    assert subject.Handler.classes[-2:] == [Child, Both]


def test_all_constructors_run(subject: ModuleType) -> None:
    email = subject.Email("ada")
    assert (email.name, email.log) == ("ada", [])

    class Timed:
        def __init__(self, *args: Any, seconds: int, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            self.seconds = seconds

    class First(Timed, subject.Email):  # type: ignore[misc,name-defined]
        pass

    class Last(subject.Email, Timed):  # type: ignore[misc,name-defined]
        pass

    for cls in (First, Last):
        made = cls("bob", seconds=5)
        assert (made.name, made.log, made.seconds) == ("bob", [], 5)


def test_other_hooks_run(subject: ModuleType) -> None:
    seen = []

    class Tagged:
        def __init_subclass__(cls, tag: str = "", **kwargs: Any) -> None:
            super().__init_subclass__(**kwargs)
            seen.append(tag)

    class One(Tagged, subject.Handler, events=("a",), tag="one"):  # type: ignore[misc,name-defined]
        pass

    class Two(subject.Handler, Tagged, events=("b",), tag="two"):  # type: ignore[misc,name-defined]
        pass

    assert seen == ["one", "two"]
    assert (One.handles, Two.handles) == (("a",), ("b",))
