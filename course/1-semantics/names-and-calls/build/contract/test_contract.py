import copy
import threading
from types import ModuleType
from typing import Any

import pytest


def containers(value: Any) -> list[int]:
    """The identities of all dicts and lists in a value."""
    if isinstance(value, dict):
        return [id(value), *(found for item in value.values() for found in containers(item))]
    if isinstance(value, list):
        return [id(value), *(found for item in value for found in containers(item))]
    return []


def test_merge_goes_into_nested_settings(subject: ModuleType) -> None:
    base = {"db": {"host": "a", "port": 1}, "debug": True, "tags": [1]}
    changes = {"db": {"port": 2, "user": "x"}, "tags": [2], "new": {"a": 1}, "debug": None}
    result = subject.merge(base, changes)
    assert result == {
        "db": {"host": "a", "port": 2, "user": "x"},
        "debug": None,
        "tags": [2],
        "new": {"a": 1},
    }
    assert list(result) == ["db", "debug", "tags", "new"]
    assert list(result["db"]) == ["host", "port", "user"]


def test_merge_with_different_shapes(subject: ModuleType) -> None:
    assert subject.merge({"a": {"b": 1}}, {"a": 5}) == {"a": 5}
    assert subject.merge({"a": 5}, {"a": {"b": 1}}) == {"a": {"b": 1}}
    assert subject.merge({"a": {"b": 1}}, {"a": {}}) == {"a": {"b": 1}}
    assert subject.merge({}, {}) == {}


def test_merge_removes_on_every_level(subject: ModuleType) -> None:
    remove = subject.REMOVE
    base = {"a": 1, "b": {"c": 2, "d": 3}}
    assert subject.merge(base, {"a": remove, "b": {"c": remove}}) == {"b": {"d": 3}}
    assert subject.merge(base, {"b": remove, "x": remove, "y": {"z": remove}}) == {"a": 1, "y": {}}


def test_merge_changes_and_shares_nothing(subject: ModuleType) -> None:
    base = {"a": {"b": [1, {"c": []}]}, "only": {"in": ["base"]}, "l": [[1]]}
    changes = {"a": {"x": [2, [3]]}, "new": [{"y": 1}], "l": [[2]]}
    before = copy.deepcopy((base, changes))
    result = subject.merge(base, changes)
    assert (base, changes) == before
    assert not set(containers(result)) & set(containers([base, changes]))
    result["a"]["b"][1]["c"].append("changed")
    result["only"]["in"].clear()
    assert (base, changes) == before


def test_merge_shares_other_objects(subject: ModuleType) -> None:
    lock = threading.Lock()  # cannot be copied
    result = subject.merge({"lock": lock, "inside": [lock]}, {})
    assert result["lock"] is lock and result["inside"][0] is lock


def test_history(subject: ModuleType) -> None:
    record, undo, entries = subject.make_history(3)
    for item in "abcd":
        record(item)
    assert entries() == ["b", "c", "d"]
    assert undo() == "d"
    entries().clear()
    assert entries() == ["b", "c"]
    assert (undo(), undo()) == ("c", "b")
    with pytest.raises(IndexError):
        undo()
    record("e")
    assert entries() == ["e"]


def test_history_with_a_start(subject: ModuleType) -> None:
    start = ["a", "b", "c"]
    record, undo, entries = subject.make_history(2, start)
    assert entries() == ["b", "c"]
    start.append("later")
    record("d")
    assert (entries(), start) == (["c", "d"], ["a", "b", "c", "later"])


def test_histories_are_independent(subject: ModuleType) -> None:
    first, second = subject.make_history(2), subject.make_history(2)
    first[0]("a")
    assert second[2]() == []
    second[0]("b")
    assert first[2]() == ["a"]


VALUES = {"a": 1, "b": 2, "c": 3}


def show(**names: Any) -> dict[str, Any]:
    return names


def test_call_with_every_kind_of_parameter(subject: ModuleType) -> None:
    def mixed(a: int, /, b: int, *args: int, c: int, d: int = 4) -> dict[str, Any]:
        return show(a=a, b=b, args=args, c=c, d=d)

    assert subject.call_with(mixed, VALUES) == {"a": 1, "b": 2, "args": (), "c": 3, "d": 4}
    assert subject.call_with(lambda: "nothing", VALUES) == "nothing"
    assert subject.call_with(lambda b: b, VALUES) == 2


def test_call_with_the_rest(subject: ModuleType) -> None:
    def rest(a: int, **options: int) -> dict[str, Any]:
        return show(a=a, options=options)

    assert subject.call_with(rest, VALUES) == {"a": 1, "options": {"b": 2, "c": 3}}


def test_call_with_a_gap_between_positions(subject: ModuleType) -> None:
    def gap(x: int = 10, a: int = 20, /, z: int = 30) -> tuple[int, int, int]:
        return x, a, z

    assert subject.call_with(gap, VALUES) == (10, 1, 30)


def test_call_with_missing_values(subject: ModuleType) -> None:
    called: list[int] = []

    def needs(a: int, x: int, /, y: int, *, z: int, w: int = 0) -> None:
        called.append(1)

    with pytest.raises(TypeError, match="x.*y.*z") as caught:
        subject.call_with(needs, VALUES)
    assert "w" not in str(caught.value).replace("with", "")
    assert called == []


def test_call_with_passes_errors_on(subject: ModuleType) -> None:
    error = TypeError("from inside")

    def fail(a: int) -> None:
        raise error

    with pytest.raises(TypeError) as caught:
        subject.call_with(fail, VALUES)
    assert caught.value is error
