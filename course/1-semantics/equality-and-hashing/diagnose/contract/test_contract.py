from collections.abc import Callable
from types import ModuleType
from typing import Any

import pytest

FUNCTIONS = ("unique_user_ids", "first_actions", "counts")


class Counted(str):
    """A user ID that counts how often it is compared."""

    comparisons = 0
    __hash__ = str.__hash__

    def __eq__(self, other: object) -> bool:
        Counted.comparisons += 1
        return str.__eq__(self, other)


@pytest.mark.keeps
def test_results_and_their_order(subject: ModuleType) -> None:
    def events() -> Any:
        for text in ("u2 open", "u1 open", "u2 close", "u3 read", "u1 close", "u2 open"):
            yield subject.Event(*text.split())

    assert subject.unique_user_ids(events()) == ["u2", "u1", "u3"]
    actions = subject.first_actions(events())
    assert list(actions.items()) == [("u2", "open"), ("u1", "open"), ("u3", "read")]
    assert list(subject.counts(events()).items()) == [("u2", 3), ("u1", 2), ("u3", 1)]


@pytest.mark.keeps
def test_types_of_the_results(subject: ModuleType) -> None:
    results = [getattr(subject, name)(iter(())) for name in FUNCTIONS]
    assert results == [[], {}, {}]
    assert [type(result) for result in results] == [list, dict, dict]


@pytest.mark.parametrize("name", FUNCTIONS)
def test_work_grows_with_the_events(subject: ModuleType, name: str) -> None:
    users = 300
    ids = [Counted(f"user {number}") for number in range(users)] * 3
    function: Callable[[Any], Any] = getattr(subject, name)
    Counted.comparisons = 0
    function(subject.Event(user_id, "open") for user_id in ids)
    # A lookup by hash takes about one comparison for each event. Searching a list takes
    # about 135,000 altogether.
    assert Counted.comparisons <= 20 * len(ids)
