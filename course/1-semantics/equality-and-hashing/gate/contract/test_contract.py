import json
from fractions import Fraction
from itertools import combinations
from types import ModuleType
from typing import Any

import pytest
from hypothesis import HealthCheck, example, given, settings
from hypothesis import strategies as st

leaves = st.sampled_from([None, True, False, 0, 1, 1.0, 0.5, "", "1", "a", "null", "true"])
documents = st.recursive(
    leaves,
    lambda inner: (
        st.lists(inner, max_size=3)
        | st.dictionaries(st.sampled_from(["", "a", "b"]), inner, max_size=3)
    ),
    max_leaves=6,
)
laws = settings(
    max_examples=500,
    derandomize=True,
    database=None,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)


def canonical(document: Any) -> str:
    """A slow text that is equal exactly for the same documents."""

    def plain(value: Any) -> Any:
        if isinstance(value, bool):
            return ["bool", value]
        if isinstance(value, int | float):
            return ["number", str(Fraction(value))]
        if isinstance(value, list):
            return ["array", *map(plain, value)]
        if isinstance(value, dict):
            return ["object", {name: plain(item) for name, item in value.items()}]
        return ["other", value]

    return json.dumps(plain(document), sort_keys=True)


def test_the_same_document(subject: ModuleType) -> None:
    left = {"a": [1, {"x": None, "y": True}], "b": 2.0}
    right = {"b": 2, "a": [1.0, {"y": True, "x": None}]}
    assert subject.freeze(left) == subject.freeze(right)
    assert hash(subject.freeze(left)) == hash(subject.freeze(right))
    assert {subject.freeze(left): "seen"}[subject.freeze(right)] == "seen"


def test_documents_that_look_alike(subject: ModuleType) -> None:
    alike = [
        True, 1, "1", "True", "true", False, 0, "0", None, "None", "null", "", [], {}, [[]], [{}],
        [1], [True], ["1"], [None], [1, 2], [2, 1], [1, [2]], [[1], 2], [[1, 2]], {"a": 1},
        {"a": True}, {"a": [1]}, ["a", 1], [["a", 1]], [[["a", 1]]], {"a": {}}, {"a": []}, {"": 1},
        "[]", "{}", '{"a": 1}', "a", ["a"], {"a": None}, {"b": 1}, {"a": 1, "b": 1},
        [["a", 1], ["b", 1]], 0.5, "0.5", -1, "-1",
    ]  # fmt: skip
    keys = [subject.freeze(document) for document in alike]
    pairs = combinations(zip(alike, keys, strict=True), 2)
    same = [(left, right) for (left, one), (right, two) in pairs if one == two]
    assert same == []
    assert len(set(keys)) == len(alike)


@laws
@given(left=documents, right=documents)
@example(left=[1], right=[True])
@example(left={"a": 1, "b": 2}, right={"b": 2, "a": 1})
def test_keys_are_equal_exactly_for_the_same_documents(
    subject: ModuleType, left: Any, right: Any
) -> None:
    one, two = subject.freeze(left), subject.freeze(right)
    assert (one == two) is (canonical(left) == canonical(right))
    if one == two:
        assert hash(one) == hash(two)


@laws
@given(document=documents)
def test_there_and_back(subject: ModuleType, document: Any) -> None:
    result = subject.thaw(subject.freeze(document))
    assert canonical(result) == canonical(document)
    if isinstance(document, dict | list):
        assert result is not document


def test_the_key_does_not_follow_the_document(subject: ModuleType) -> None:
    document = {"a": [1, {"b": []}]}
    key = subject.freeze(document)
    before, number = subject.thaw(key), hash(key)
    document["a"][1]["b"].append("changed")  # type: ignore[index]
    subject.thaw(key)["a"].clear()
    assert subject.thaw(key) == before == {"a": [1, {"b": []}]}
    assert hash(key) == number


@pytest.mark.parametrize("deep", [False, True], ids=["alone", "inside"])
@pytest.mark.parametrize(
    ("value", "error"),
    [
        ((1, 2), TypeError),
        ({1, 2}, TypeError),
        (b"a", TypeError),
        (object(), TypeError),
        (1j, TypeError),
        ({1: "a"}, TypeError),
        ({None: "a"}, TypeError),
        (float("nan"), ValueError),
        (float("-inf"), ValueError),
    ],
    ids=str,
)
def test_what_is_not_json(
    subject: ModuleType, value: Any, error: type[Exception], deep: bool
) -> None:
    with pytest.raises(error):
        subject.freeze({"a": [{"b": value}]} if deep else value)
