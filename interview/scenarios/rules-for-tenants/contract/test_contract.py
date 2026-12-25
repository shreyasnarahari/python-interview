import re
import threading
from collections import Counter
from types import ModuleType
from typing import Any

import pytest

from tests.concurrency import in_thread, look_at_every_line


def rules(subject: ModuleType, **labels: str) -> list[Any]:
    return [subject.Rule(pattern, label) for label, pattern in labels.items()]


class SlowCompiler:
    """Compiling a pattern that contains "slow" waits until the test allows it."""

    def __init__(self) -> None:
        self.calls: Counter[str] = Counter()
        self.waiting, self.go_on = threading.Event(), threading.Event()

    def __call__(self, pattern: str) -> re.Pattern[str]:
        self.calls[pattern] += 1
        if "slow" in pattern:
            self.waiting.set()
            assert self.go_on.wait(5)
        return re.compile(pattern)


def test_the_first_match_wins(subject: ModuleType) -> None:
    classifier = subject.Classifier()
    assert classifier.classify("a", "hello") is None
    assert classifier.update("a", 1, rules(subject, greeting="hel+o", any="."))
    assert classifier.classify("a", "say hello") == "greeting"
    assert classifier.classify("a", "bye") == "any"
    assert classifier.classify("a", "") is None
    assert classifier.classify("b", "hello") is None
    assert classifier.update("a", 2, [])
    assert classifier.classify("a", "hello") is None


def test_the_highest_version_wins(subject: ModuleType) -> None:
    classifier = subject.Classifier()
    assert classifier.update("a", 5, rules(subject, five=".")) is True
    for version in (4, 5, -1):
        assert classifier.update("a", version, rules(subject, other=".")) is False
    assert classifier.classify("a", "x") == "five"
    assert classifier.update("b", 1, rules(subject, one=".")) is True
    assert classifier.classify("b", "x") == "one"


def test_a_wrong_pattern_changes_nothing(subject: ModuleType) -> None:
    classifier = subject.Classifier()
    classifier.update("a", 1, rules(subject, old="."))
    with pytest.raises(ValueError, match=r"\(oops"):
        classifier.update("a", 2, rules(subject, new=".", wrong="(oops"))
    assert classifier.classify("a", "x") == "old"
    assert classifier.update("a", 2, rules(subject, new=".")) is True
    assert classifier.classify("a", "x") == "new"


def test_a_slow_update_cannot_overwrite_a_newer_one(subject: ModuleType) -> None:
    compiler = SlowCompiler()
    classifier = subject.Classifier(compiler)
    late = in_thread(classifier.update, "a", 2, rules(subject, two="slow|x"))
    assert compiler.waiting.wait(5)
    newer = in_thread(classifier.update, "a", 3, rules(subject, three="x"))
    try:
        assert newer.result(timeout=2) is True, "nobody may wait for the slow one"
        other = in_thread(classifier.update, "b", 1, rules(subject, other="x"))
        assert other.result(timeout=2) is True
        assert in_thread(classifier.classify, "a", "x").result(timeout=2) == "three"
    finally:
        compiler.go_on.set()
    assert late.result(timeout=5) is False
    assert classifier.classify("a", "x") == "three"


def test_each_pattern_is_compiled_once(subject: ModuleType) -> None:
    compiler = SlowCompiler()
    classifier = subject.Classifier(compiler)
    classifier.update("a", 1, rules(subject, first="a", second="b"))
    for _ in range(5):
        classifier.classify("a", "a b c")
    assert compiler.calls == {"a": 1, "b": 1}


def test_no_mixture_of_two_versions(subject: ModuleType) -> None:
    """Look before every line of update(): both answers come from the same version."""
    classifier = subject.Classifier()
    classifier.update("a", 1, rules(subject, old_x="x", old_y="y"))
    seen = look_at_every_line(
        subject,
        lambda: classifier.update("a", 2, rules(subject, new_y="y", new_x="x")),
        lambda: classifier.classify("a", "xy"),
    )
    assert set(seen) <= {"old_x", "new_y"}
    assert classifier.classify("a", "xy") == "new_y"
