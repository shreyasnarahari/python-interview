from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import pytest

from tests.static_typing import mypy_report, ways_around_typing

USAGE = """\
from typing import assert_type

from submission import retry


@retry
def scale(value: int, /, *, factor: int = 2) -> int:
    return value * factor


@retry
def find(name: str) -> str | None:
    return None


assert_type(scale(3), int)
assert_type(scale(3, factor=4), int)
assert_type(find("ada"), str | None)
scale("3")  # rejected
scale(value=3)  # rejected
scale(3, 4)  # rejected
scale(3, factor="4")  # rejected
scale()  # rejected
"""


class Service:
    """Fail with the given errors first, then answer."""

    def __init__(self, *errors: Exception, answer: object = "answer") -> None:
        self.errors, self.answer, self.calls = list(errors), answer, 0

    def __call__(self, *args: object, **kwargs: object) -> object:
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        return self.answer or (args, kwargs)


def wrap(subject: ModuleType, service: Service) -> Callable[..., object]:
    def ask(*args: object, **kwargs: object) -> object:
        """Ask the service."""
        return service(*args, **kwargs)

    decorated: Callable[..., object] = subject.retry(ask)
    return decorated


@pytest.mark.keeps
def test_success_and_metadata(subject: ModuleType) -> None:
    service = Service(answer=None)
    ask = wrap(subject, service)
    assert ask(1, two=2) == ((1,), {"two": 2})
    assert service.calls == 1
    assert (ask.__name__, ask.__doc__) == ("ask", "Ask the service.")


@pytest.mark.keeps
def test_success_after_failures(subject: ModuleType) -> None:
    service = Service(subject.TransientError(), subject.TransientError())
    assert wrap(subject, service)() == "answer"
    assert service.calls == 3


def test_the_last_error_is_raised(subject: ModuleType) -> None:
    errors = [subject.TransientError(f"attempt {number}") for number in range(1, 5)]
    service = Service(*errors)
    with pytest.raises(subject.TransientError, match="attempt 3"):
        wrap(subject, service)()
    assert service.calls == 3


@pytest.mark.keeps
def test_other_errors_are_not_retried(subject: ModuleType) -> None:
    service = Service(LookupError("no such user"))
    with pytest.raises(LookupError):
        wrap(subject, service)()
    assert service.calls == 1


@pytest.mark.timeout(60)
def test_the_checker_still_knows_the_signature(
    subject: ModuleType, subject_path: Path, tmp_path: Path
) -> None:
    pytest.importorskip("mypy")
    assert mypy_report(subject_path, USAGE, tmp_path) == []
    assert ways_around_typing(subject_path) == set()
