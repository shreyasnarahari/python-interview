from collections.abc import Iterator
from itertools import count, islice
from types import ModuleType
from typing import Any

import pytest


class Stream:
    """An iterator that counts what was read, and knows whether it was closed."""

    def __init__(self, items: Any) -> None:
        self.items = iter(items)
        self.read = self.asked_after_the_end = self.closed = 0
        self.ended = False

    def __iter__(self) -> Iterator[Any]:
        return self

    def __next__(self) -> Any:
        if self.ended:
            self.asked_after_the_end += 1
        try:
            item = next(self.items)
        except StopIteration:
            self.ended = True
            raise
        self.read += 1
        return item

    def close(self) -> None:
        self.closed += 1


# ------------------------------------------------------------------- batches


def test_batches(subject: ModuleType) -> None:
    assert list(subject.batches("abcde", 2)) == [["a", "b"], ["c", "d"], ["e"]]
    assert list(subject.batches([1, 2], 2)) == [[1, 2]]
    assert list(subject.batches([], 2)) == []
    assert list(subject.batches("ab", 1)) == [["a"], ["b"]]


def test_batches_read_only_what_is_needed(subject: ModuleType) -> None:
    stream = Stream(count())
    found = subject.batches(stream, 3)
    assert stream.read == 0
    first = next(found)
    assert (first, stream.read) == ([0, 1, 2], 3)
    first.clear()
    assert next(found) == [3, 4, 5]
    assert first == []


@pytest.mark.parametrize("size", [0, -1])
def test_batches_check_the_size_at_once(subject: ModuleType, size: int) -> None:
    with pytest.raises(ValueError):
        subject.batches([1], size)


# ------------------------------------------------------------------ Peekable


def test_peekable_shows_without_taking(subject: ModuleType) -> None:
    stream = Stream([None, 0, "x"])
    items = subject.Peekable(stream)
    assert stream.read == 0
    assert items.peek() is None and items.peek("default") is None and bool(items)
    assert stream.read == 1
    assert next(items) is None
    assert stream.read == 1
    assert next(items) == 0
    assert stream.read == 2
    assert items.peek() == "x"
    assert list(items) == ["x"]


def test_peekable_at_the_end(subject: ModuleType) -> None:
    stream = Stream([1])
    items = subject.Peekable(stream)
    assert iter(items) is items
    assert next(items) == 1
    assert not items
    assert items.peek("default") == "default" and items.peek(None) is None
    for ask in (items.peek, lambda: next(items)):
        with pytest.raises(StopIteration):
            ask()
    assert list(items) == []
    assert stream.asked_after_the_end == 0


# -------------------------------------------------------------- merge_sorted


def test_merge_sorted(subject: ModuleType) -> None:
    assert list(subject.merge_sorted([1, 4, 6], [2, 4], [], [0])) == [0, 1, 2, 4, 4, 6]
    assert list(subject.merge_sorted()) == []


def test_merge_by_key_without_comparing_items(subject: ModuleType) -> None:
    calls: list[str] = []

    def key(item: dict[str, Any]) -> int:
        calls.append(item["name"])
        return int(item["at"])

    def item(at: int, name: str) -> dict[str, Any]:  # dicts cannot be compared
        return {"at": at, "name": name}

    first = [item(1, "a"), item(3, "b"), item(3, "c")]
    second = [item(1, "d"), item(2, "e"), item(3, "f")]
    merged = subject.merge_sorted(iter(first), iter(second), key=key)
    assert "".join(entry["name"] for entry in merged) == "adebcf"
    assert sorted(calls) == list("abcdef")


def test_merge_of_endless_streams(subject: ModuleType) -> None:
    streams = [Stream(count(start, 3)) for start in range(3)]
    merged = subject.merge_sorted(*streams)
    assert list(islice(merged, 7)) == list(range(7))
    assert all(stream.read <= 4 for stream in streams)
    merged.close()


@pytest.mark.parametrize("taken", [0, 1, 3, 99])
def test_sources_are_closed(subject: ModuleType, taken: int) -> None:
    streams = [Stream([1, 2, 3]), Stream([2, 5]), Stream([])]
    merged = subject.merge_sorted(*streams)
    list(islice(merged, taken))
    merged.close()
    assert [stream.closed for stream in streams] == [1, 1, 1]


def test_sources_are_closed_after_an_error(subject: ModuleType) -> None:
    class InjectedError(Exception):
        pass

    def broken() -> Iterator[int]:
        yield 1
        raise InjectedError

    healthy = Stream([2, 3])
    with pytest.raises(InjectedError):
        list(subject.merge_sorted(broken(), healthy))
    assert healthy.closed == 1
