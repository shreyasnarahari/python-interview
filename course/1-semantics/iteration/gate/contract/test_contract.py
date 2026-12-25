import random
from collections.abc import Iterator
from types import ModuleType
from typing import Any

import pytest

from tests.concurrency import in_thread


class Stream:
    def __init__(self, items: Any) -> None:
        self.items, self.read, self.closed = iter(items), 0, 0

    def __iter__(self) -> Iterator[Any]:
        return self

    def __next__(self) -> Any:
        item = next(self.items)
        self.read += 1
        return item

    def close(self) -> None:
        self.closed += 1


def events(subject: ModuleType, text: str) -> list[Any]:
    """ "1a 2b" gives an event of user a at 1 and one of user b at 2."""
    return [subject.Event(int(part[:-1]), part[-1]) for part in text.split()]


def found(subject: ModuleType, text: str, gap: float) -> list[tuple[Any, ...]]:
    return [tuple(session) for session in subject.sessions(iter(events(subject, text)), gap)]


def test_pauses_separate_sessions(subject: ModuleType) -> None:
    assert found(subject, "1a 4a 7a 11a", 3) == [("a", 1, 7, 3), ("a", 11, 11, 1)]
    assert found(subject, "1a 1a 2a", 0) == [("a", 1, 1, 2), ("a", 2, 2, 1)]
    assert found(subject, "", 3) == []


def test_users_do_not_mix(subject: ModuleType) -> None:
    text = "1a 2b 3a 4b 9b"
    assert found(subject, text, 3) == [("a", 1, 3, 2), ("b", 2, 4, 2), ("b", 9, 9, 1)]


def test_order_of_sessions_that_end_together(subject: ModuleType) -> None:
    # b was first in the stream, but its last event came after that of a.
    assert [s[0] for s in found(subject, "1b 1a 2c 3a 3b 9d", 2)] == ["c", "a", "b", "d"]
    assert [s[0] for s in found(subject, "1b 1a 1b", 2)] == ["a", "b"]


def test_a_session_comes_as_soon_as_it_is_over(subject: ModuleType) -> None:
    stream = Stream(events(subject, "1a 2b 5b 9c 20d"))
    result = subject.sessions(stream, 3)
    assert stream.read == 0
    assert (tuple(next(result)), stream.read) == (("a", 1, 1, 1), 3)
    assert (tuple(next(result)), stream.read) == (("b", 2, 5, 2), 4)
    assert (tuple(next(result)), stream.read) == (("c", 9, 9, 1), 5)
    result.close()


def test_unsorted_events(subject: ModuleType) -> None:
    result = subject.sessions(iter(events(subject, "1a 9b 8c")), 3)
    assert tuple(next(result)) == ("a", 1, 1, 1)
    with pytest.raises(ValueError):
        next(result)


def test_a_negative_gap_is_refused_at_once(subject: ModuleType) -> None:
    with pytest.raises(ValueError):
        subject.sessions([], -1)


@pytest.mark.parametrize("taken", [0, 1, 9])
def test_the_source_is_closed(subject: ModuleType, taken: int) -> None:
    stream = Stream(events(subject, "1a 9b 20c"))
    result = subject.sessions(stream, 3)
    for _ in range(taken):
        next(result, None)
    result.close()
    assert stream.closed == 1


def test_many_open_sessions(subject: ModuleType) -> None:
    users = 100_000

    def stream() -> Iterator[Any]:
        for time in range(2 * users):
            yield subject.Event(time, str(time % users))

    def count() -> tuple[int, int]:
        total = events_seen = 0
        for session in subject.sessions(stream(), users - 1):
            total += 1
            events_seen += session.events
        return total, events_seen

    assert in_thread(count).result(timeout=8) == (2 * users, 2 * users)

    def one_session_each() -> int:
        return sum(1 for _ in subject.sessions(stream(), users))

    assert in_thread(one_session_each).result(timeout=8) == users


def test_against_a_simple_version(subject: ModuleType) -> None:
    for seed in range(200):
        chance = random.Random(seed)
        gap, time, items = chance.randint(0, 4), 0, []
        for _ in range(chance.randint(0, 25)):
            time += chance.choice([0, 0, 1, 1, 2, 5])
            items.append(subject.Event(time, chance.choice("abc")))
        # One user at a time, with the position of the last event to decide the order.
        expected = []
        for user in "abc":
            current: list[int] = []
            for index, event in enumerate(items):
                if event.user != user:
                    continue
                if current and event.time - items[current[-1]].time > gap:
                    expected.append(current)
                    current = []
                current.append(index)
            expected += [current] if current else []
        expected.sort(key=lambda indexes: indexes[-1])
        simple = [(items[i[0]].user, items[i[0]].time, items[i[-1]].time, len(i)) for i in expected]
        assert [tuple(s) for s in subject.sessions(iter(items), gap)] == simple, seed
