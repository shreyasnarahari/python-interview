import copy
import json
from types import ModuleType
from typing import Any

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st


class InjectedError(Exception):
    """Raised by a test; no submission can raise it by accident."""


def document() -> dict[str, Any]:
    return {
        "users": [{"name": "ada", "tags": ["a"]}, {"name": "bo", "tags": []}],
        "settings": {"theme": {"dark": True}, "size": 1},
        "log": [1, 2, 3],
    }


def test_only_the_changed_branch_is_new(subject: ModuleType) -> None:
    old = document()

    def change(draft: Any) -> str:
        draft["users"][0]["name"] = "grace"
        draft["log"].append(4)
        return "ignored"

    new = subject.produce(old, change)
    assert old == document()
    assert new["users"][0] == {"name": "grace", "tags": ["a"]}
    assert new["log"] == [1, 2, 3, 4]
    assert new["users"][0]["tags"] is old["users"][0]["tags"]
    assert new["users"][1] is old["users"][1]
    assert new["settings"] is old["settings"]


@pytest.mark.parametrize(
    "change",
    [
        lambda draft: None,
        lambda draft: draft["log"].append(4) or draft["log"].pop(),
        lambda draft: draft["users"][0].update(tags=["a"]),
        lambda draft: draft.update(users=draft.pop("users")),
        lambda draft: draft["settings"].update(theme=draft["settings"].pop("theme")),
    ],
    ids=["nothing", "and back", "equal value", "moved to the end", "key order"],
)
def test_no_change_gives_the_same_document(subject: ModuleType, change: Any) -> None:
    old = document()
    assert subject.produce(old, change) is old


def test_an_error_changes_nothing(subject: ModuleType) -> None:
    old = document()

    def change(draft: Any) -> None:
        draft["users"].clear()
        raise InjectedError

    with pytest.raises(InjectedError):
        subject.produce(old, change)
    assert old == document()


@pytest.mark.parametrize(("before", "after"), [(1, True), (True, 1), (1, 1.0), (0, False)])
def test_equal_values_of_another_type(subject: ModuleType, before: Any, after: Any) -> None:
    def in_dict(draft: Any) -> None:
        draft["x"] = after

    def in_list(draft: Any) -> None:
        draft[0] = after

    assert type(subject.produce({"x": before}, in_dict)["x"]) is type(after)
    assert type(subject.produce([before], in_list)[0]) is type(after)


def test_other_changes_of_shape(subject: ModuleType) -> None:
    def change(draft: Any) -> None:
        draft["a"] = {}
        draft["b"] = []
        del draft["c"]
        draft["d"] = None

    assert subject.produce({"a": [], "b": {}, "c": None}, change) == {"a": {}, "b": [], "d": None}


def test_nan_is_unchanged(subject: ModuleType) -> None:
    old = {"x": [float("nan")], "y": 1}
    assert subject.produce(old, lambda draft: None) is old
    assert subject.produce(old, lambda draft: draft.update(y=2))["x"] is old["x"]


def test_one_object_in_two_places(subject: ModuleType) -> None:
    shared = ["a"]
    old = {"left": shared, "right": shared}
    new = subject.produce(old, lambda draft: draft["left"].append("b"))
    assert new == {"left": ["a", "b"], "right": ["a"]}
    assert new["right"] is shared


def test_a_draft_that_somebody_kept(subject: ModuleType) -> None:
    kept: list[Any] = []

    def change(draft: Any) -> None:
        draft["log"].append(4)
        draft["new"] = {"list": [1]}
        kept.extend([draft, draft["log"], draft["new"], draft["new"]["list"]])

    old = document()
    new = subject.produce(old, change)
    expected = copy.deepcopy(new)
    for part in kept:
        part.clear()
    assert new == expected
    assert old == document()


leaves = st.none() | st.booleans() | st.integers(0, 2) | st.sampled_from(["", "a"])
trees = st.recursive(
    leaves,
    lambda inner: (
        st.lists(inner, max_size=3) | st.dictionaries(st.sampled_from("ab"), inner, max_size=2)
    ),
    max_leaves=8,
)


def text(value: Any) -> str:
    return json.dumps(value, sort_keys=True)


def check_sharing(old: Any, new: Any) -> None:
    """Containers at the same place are the same object exactly if the content is the same."""
    if type(old) not in (dict, list) or type(old) is not type(new):
        return
    assert (old is new) == (text(old) == text(new))
    places = old.keys() & new.keys() if type(old) is dict else range(min(len(old), len(new)))
    for place in places:
        check_sharing(old[place], new[place])


@settings(
    max_examples=300,
    derandomize=True,
    database=None,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(old=st.lists(trees, max_size=3), replacement=st.lists(trees, max_size=3))
def test_random_documents(subject: ModuleType, old: Any, replacement: Any) -> None:
    before = text(old)
    new = subject.produce(old, lambda draft: draft.__setitem__(slice(None), replacement))
    assert text(old) == before
    assert text(new) == text(replacement)
    check_sharing(old, new)
