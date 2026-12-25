from collections.abc import Hashable, Mapping
from types import ModuleType
from typing import Any

import pytest

# -------------------------------------------------------------------- unique


def test_unique_keeps_the_first_in_order(subject: ModuleType) -> None:
    assert subject.unique(iter("banana")) == ["b", "a", "n"]
    assert subject.unique([]) == []
    first, second = 1, 1.0
    [found] = subject.unique([first, second])
    assert type(found) is int


def test_unique_with_a_key(subject: ModuleType) -> None:
    calls: list[str] = []

    def key(word: str) -> str:
        calls.append(word)
        return word.lower()

    assert subject.unique(["B", "a", "b", "A"], key=key) == ["B", "a"]
    assert calls == ["B", "a", "b", "A"]


def test_unique_without_hashes(subject: ModuleType) -> None:
    assert subject.unique([[1], 1, [1], [2], 1, {"a": 1}, {"a": 1}]) == [[1], 1, [2], {"a": 1}]
    assert subject.unique(["ab", "ba", "c"], key=sorted) == ["ab", "c"]
    assert subject.unique([(1, [2]), (1, [2])]) == [(1, [2])]


class Counted(str):
    comparisons = 0
    __hash__ = str.__hash__

    def __eq__(self, other: object) -> bool:
        Counted.comparisons += 1
        return str.__eq__(self, other)


def test_unique_does_not_compare_everything(subject: ModuleType) -> None:
    values = [Counted(f"value {number}") for number in range(400)] * 2
    Counted.comparisons = 0
    assert len(subject.unique(values)) == 400
    # Finding a repeated value takes about one comparison. A list would need 100,000.
    assert Counted.comparisons <= 8000


# ----------------------------------------------------------------------- top


def test_top(subject: ModuleType) -> None:
    assert subject.top(iter("abcab"), 2) == [("a", 2), ("b", 2)]
    assert subject.top(["z", "z", "c", "b", "a"], 3) == [("z", 2), ("a", 1), ("b", 1)]
    assert subject.top(["b", "a", "c"], 1) == [("a", 1)]
    assert subject.top(["x"], 0) == []
    assert subject.top(["x"], 5) == [("x", 1)]
    with pytest.raises(ValueError):
        subject.top(["x"], -1)


# ------------------------------------------------------- CaseInsensitiveDict


def test_dict_ignores_the_case(subject: ModuleType) -> None:
    headers = subject.CaseInsensitiveDict({"Content-Type": "html"})
    headers["ACCEPT"] = "all"
    assert (headers["content-type"], headers["Accept"]) == ("html", "all")
    assert "CONTENT-TYPE" in headers and "Content" not in headers
    assert headers.get("accept") == "all"
    assert subject.CaseInsensitiveDict([("straße", 1)])["STRASSE"] == 1
    del headers["accept"]
    assert len(headers) == 1
    with pytest.raises(KeyError):
        del headers["accept"]


def test_dict_keeps_spelling_and_place(subject: ModuleType) -> None:
    headers = subject.CaseInsensitiveDict([("B", 1), ("a", 2)])
    headers["b"] = 3
    assert list(headers.items()) == [("B", 3), ("a", 2)]
    assert len(headers) == 2


def test_dict_equality(subject: ModuleType) -> None:
    headers: Any = subject.CaseInsensitiveDict({"A": 1, "b": 2})
    assert headers == subject.CaseInsensitiveDict({"B": 2, "a": 1})
    assert headers == {"a": 1, "B": 2} and {"a": 1, "B": 2} == headers
    assert headers != {"a": 1} and headers != {"a": 1, "b": 3}
    assert headers != {"a": 1, "b": 2, "c": 3} and headers != {"a": 1, "b": 2, 5: 1}
    assert headers != [("A", 1), ("b", 2)]
    assert headers != {"a": 1, "A": 9, "b": 2}
    empty: Any = {}
    assert subject.CaseInsensitiveDict() == empty


def test_dict_with_other_objects_as_keys(subject: ModuleType) -> None:
    headers: Any = subject.CaseInsensitiveDict({"a": 1})
    assert 5 not in headers and None not in headers
    assert headers.get(5, "default") == "default"
    with pytest.raises(KeyError):
        headers[5]
    with pytest.raises(KeyError):
        del headers[5]
    with pytest.raises(TypeError):
        headers[5] = 1
    assert len(headers) == 1


def test_dict_is_a_mapping_without_a_hash(subject: ModuleType) -> None:
    headers = subject.CaseInsensitiveDict({"a": 1})
    with pytest.raises(TypeError):
        hash(headers)
    assert isinstance(headers, Mapping) and not isinstance(headers, Hashable)
