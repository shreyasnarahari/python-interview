"""Reference for threads-and-races/gate.

Readers take no lock at all. They read one reference to an object that never changes, and keep
using that object. Writers prepare everything first, then replace the reference. The lock is
only for writers: "read the version, add one, store" is a compound step.

Slow expressions: check rules before accepting them (review, a time budget in a subprocess, or
an engine without backtracking), because a thread that is inside re.search cannot be stopped.
A laptop benchmark proves nothing about the p99 latency of the real service: it has other
traffic, other hardware and other neighbors.
"""

import re
import threading
from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    pattern: str
    label: str


class InvalidRuleError(ValueError):
    def __init__(self, index: int, pattern: str) -> None:
        super().__init__(f"rule {index} is not a valid expression: {pattern!r}")
        self.index = index


@dataclass(frozen=True, slots=True)
class _Snapshot:
    version: int
    rules: tuple[tuple[re.Pattern[str], str], ...]

    def classify(self, text: str) -> str | None:
        return next((label for pattern, label in self.rules if pattern.search(text)), None)


class Classifier:
    def __init__(self) -> None:
        self._writing = threading.Lock()
        self._current = _Snapshot(0, ())

    def classify(self, text: str) -> str | None:
        return self._current.classify(text)

    def classify_many(self, texts: Iterable[str]) -> tuple[int, list[str | None]]:
        snapshot = self._current
        return snapshot.version, [snapshot.classify(text) for text in texts]

    def replace_rules(self, rules: Iterable[Rule]) -> int:
        compiled = []
        for index, rule in enumerate(rules):
            try:
                compiled.append((re.compile(rule.pattern), rule.label))
            except re.error as error:
                raise InvalidRuleError(index, rule.pattern) from error
        with self._writing:
            version = self._current.version + 1
            self._current = _Snapshot(version, tuple(compiled))
        return version
