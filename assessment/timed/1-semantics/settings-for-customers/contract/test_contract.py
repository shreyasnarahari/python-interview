import copy
from collections.abc import Iterator
from types import ModuleType
from typing import Any

import pytest


@pytest.fixture(autouse=True)
def defaults(subject: ModuleType) -> Iterator[dict[str, Any]]:
    before = copy.deepcopy(subject.DEFAULTS)
    yield before
    subject.DEFAULTS.clear()
    subject.DEFAULTS.update(before)


@pytest.mark.keeps
def test_plain_values(subject: ModuleType, defaults: dict[str, Any]) -> None:
    assert subject.settings_for({}) == defaults
    found = subject.settings_for({"retries": 5, "languages": ["de"], "new": 1})
    assert found == {**defaults, "retries": 5, "languages": ["de"], "new": 1}


@pytest.mark.parametrize("value", [0, False, None, "", []], ids=repr)
def test_values_that_are_not_true(subject: ModuleType, value: object) -> None:
    found = subject.settings_for({"retries": value, "languages": value})
    assert found["retries"] == value and type(found["retries"]) is type(value)
    assert found["languages"] == value


def test_dictionaries_inside(subject: ModuleType, defaults: dict[str, Any]) -> None:
    found = subject.settings_for({"theme": {"font": {"size": 9}}, "extra": {"a": {"b": 1}}})
    assert found["theme"] == {"dark": False, "font": {"name": "serif", "size": 9}}
    assert found["extra"] == {"a": {"b": 1}}
    assert subject.settings_for({"theme": None, "retries": {"min": 1}}) == {
        **defaults,
        "theme": None,
        "retries": {"min": 1},
    }


def test_nothing_is_shared(subject: ModuleType, defaults: dict[str, Any]) -> None:
    own = {"theme": {"dark": True}, "extra": {"tags": [1]}}
    found = subject.settings_for(own)
    found["theme"]["font"]["size"] = 99
    found["languages"].append("xx")
    found["extra"]["tags"].append(2)
    assert own == {"theme": {"dark": True}, "extra": {"tags": [1]}}
    assert subject.DEFAULTS == defaults
    assert subject.settings_for({}) == defaults
