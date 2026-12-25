from collections import Counter
from types import ModuleType

import pytest


class Stop(BaseException):
    """Like KeyboardInterrupt, but an escaped one does not end the whole test run."""


class Disk:
    """A fake for copy() and unlock(). "plan" gives the errors of the first attempts."""

    def __init__(self, plan: dict[str, list[BaseException]] | None = None) -> None:
        self.plan = plan or {}
        self.attempts: Counter[str] = Counter()
        self.order: list[str] = []
        self.unlocked = 0

    def copy(self, name: str) -> None:
        assert not self.unlocked, "unlock() was called too early"
        self.attempts[name] += 1
        self.order.append(name)
        errors = self.plan.get(name, [])
        if len(errors) >= self.attempts[name]:
            raise errors[self.attempts[name] - 1]

    def unlock(self) -> None:
        self.unlocked += 1


@pytest.mark.keeps
def test_everything_is_copied(subject: ModuleType) -> None:
    disk = Disk({"b": [OSError(), OSError()]})
    assert subject.backup(iter("abc"), disk.copy, disk.unlock) == ["a", "b", "c"]
    assert disk.order == ["a", "b", "b", "b", "c"]
    assert disk.unlocked == 1
    assert subject.backup([], disk.copy, Disk().unlock) == []


def test_failures_are_reported_with_name_and_cause(subject: ModuleType) -> None:
    last = {name: OSError(f"disk error {name}") for name in "bd"}
    disk = Disk({name: [OSError(), OSError(), error] for name, error in last.items()})
    with pytest.raises(ExceptionGroup) as caught:
        subject.backup("abcd", disk.copy, disk.unlock)
    failures = caught.value.exceptions
    assert [type(failure) for failure in failures] == [subject.BackupError] * 2
    assert [getattr(failure, "name", None) for failure in failures] == ["b", "d"]
    assert [failure.__cause__ for failure in failures] == [last["b"], last["d"]]
    assert disk.attempts == {"a": 1, "b": 3, "c": 1, "d": 3}
    assert disk.unlocked == 1


@pytest.mark.parametrize(
    "error", [NameError("typo"), Stop(), SystemExit(1)], ids=lambda e: type(e).__name__
)
def test_other_errors_end_the_job(subject: ModuleType, error: BaseException) -> None:
    disk = Disk({"b": [error]})
    with pytest.raises(type(error)) as caught:
        subject.backup("abc", disk.copy, disk.unlock)
    assert caught.value is error
    assert disk.order == ["a", "b"]
    assert disk.unlocked == 1


@pytest.mark.keeps
def test_an_error_while_unlocking_is_not_lost(subject: ModuleType) -> None:
    def unlock() -> None:
        raise LookupError("no such lock")

    with pytest.raises(LookupError):
        subject.backup("a", Disk().copy, unlock)
