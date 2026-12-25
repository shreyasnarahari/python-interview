import re
import threading
from collections.abc import Iterator
from types import ModuleType
from typing import Any

import pytest

from tests.concurrency import in_thread, look_at_every_line


@pytest.fixture
def regex_calls(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Record calls of the functions in re that may compile an expression."""
    calls: list[str] = []

    def record(name: str) -> None:
        real = getattr(re, name)

        def wrapper(*args: Any, **kwargs: Any) -> Any:
            calls.append(name)
            return real(*args, **kwargs)

        monkeypatch.setattr(re, name, wrapper)

    for name in ("compile", "search", "match", "fullmatch", "findall", "finditer"):
        record(name)
    return calls


def rules(subject: ModuleType, *pairs: tuple[str, str]) -> list[Any]:
    return [subject.Rule(pattern, label) for pattern, label in pairs]


def test_the_first_matching_rule_wins(subject: ModuleType) -> None:
    classifier = subject.Classifier()
    assert classifier.classify("error 42") is None
    assert classifier.replace_rules(rules(subject, (r"\d+", "number"), ("error", "error"))) == 1
    assert classifier.classify("error 42") == "number"
    assert classifier.classify("an error") == "error"
    assert classifier.classify("fine") is None
    assert classifier.replace_rules(rules(subject, ("fine", "ok"))) == 2
    assert classifier.classify_many(["fine", "error"]) == (2, ["ok", None])


def test_a_batch_uses_one_version(subject: ModuleType) -> None:
    classifier = subject.Classifier()
    classifier.replace_rules(rules(subject, ("x", "old")))

    def texts() -> Iterator[str]:
        yield "x"
        classifier.replace_rules(rules(subject, ("x", "new")))
        yield "x"

    batch = in_thread(classifier.classify_many, texts())
    assert batch.result(timeout=1) == (1, ["old", "old"])
    assert classifier.classify_many(["x"]) == (2, ["new"])


def test_unfinished_rules_are_never_used(subject: ModuleType) -> None:
    classifier = subject.Classifier()
    classifier.replace_rules(rules(subject, ("x", "old")))
    seen: list[object] = []

    def slow_rules() -> Iterator[Any]:
        yield subject.Rule("y", "new")
        looking = in_thread(classifier.classify_many, ["x", "y"])
        seen.append(looking.result(timeout=1))
        yield subject.Rule("x", "new")

    assert classifier.replace_rules(slow_rules()) == 2
    assert seen == [(1, ["old", None])]
    assert classifier.classify_many(["x", "y"]) == (2, ["new", "new"])


def test_an_invalid_rule_changes_nothing(subject: ModuleType) -> None:
    classifier = subject.Classifier()
    classifier.replace_rules(rules(subject, ("x", "old")))
    with pytest.raises(subject.InvalidRuleError) as caught:
        classifier.replace_rules(rules(subject, ("x", "new"), ("(", "broken")))
    assert caught.value.index == 1
    assert classifier.classify_many(["x"]) == (1, ["old"])
    assert classifier.replace_rules(rules(subject, ("x", "newer"))) == 2


# "regex_calls" comes before "subject", so re is replaced before the module is imported.
def test_classifying_never_compiles(regex_calls: list[str], subject: ModuleType) -> None:
    classifier = subject.Classifier()
    classifier.replace_rules(rules(subject, ("x", "found")))
    regex_calls.clear()
    assert classifier.classify("x") == "found"
    assert classifier.classify_many(["x", "y"]) == (1, ["found", None])
    assert regex_calls == []


def test_simultaneous_replacements_get_their_own_version(subject: ModuleType) -> None:
    classifier = subject.Classifier()
    numbers = iter(range(1000))
    label_of: dict[int, str] = {}

    def replace() -> int:
        label = f"rules {next(numbers)}"
        version: int = classifier.replace_rules(rules(subject, ("x", label)))
        assert version not in label_of, f"two calls returned version {version}"
        label_of[version] = label
        return version

    versions = look_at_every_line(subject, replace, replace)
    assert versions
    assert sorted(label_of) == list(range(1, len(label_of) + 1))
    assert classifier.classify_many(["x"]) == (len(label_of), [label_of[len(label_of)]])


def test_version_and_rules_belong_together(subject: ModuleType) -> None:
    classifier = subject.Classifier()
    classifier.replace_rules(rules(subject, ("x", "rules 1")))
    seen = look_at_every_line(
        subject,
        lambda: classifier.replace_rules(rules(subject, ("x", "rules 2"))),
        lambda: classifier.classify_many(["x"]),
    )
    assert seen
    assert all(labels == [f"rules {version}"] for version, labels in seen)


def test_readers_do_not_wait_for_each_other(subject: ModuleType) -> None:
    classifier = subject.Classifier()
    classifier.replace_rules(rules(subject, ("x", "found")))
    release = threading.Event()

    def slow_texts() -> Iterator[str]:
        yield "x"
        release.wait(5)

    slow = in_thread(classifier.classify_many, slow_texts())
    try:
        assert in_thread(classifier.classify, "x").result(timeout=1) == "found"
        replaced = in_thread(classifier.replace_rules, rules(subject, ("x", "new")))
        assert replaced.result(timeout=1) == 2
    finally:
        release.set()
    assert slow.result(timeout=2) == (1, ["found"])
