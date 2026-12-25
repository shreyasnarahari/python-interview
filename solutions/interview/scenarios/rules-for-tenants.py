"""Reference for CI2 with new constraints.

A tenant's rules are one immutable value: a version and a tuple of compiled patterns. classify()
reads the reference once, and then works with whatever it got. It needs no lock.

update() compiles without a lock, because that is slow. When it is done, the world may have changed.
So the decision "is mine newer?" and the replacement belong together, under a lock that is held for
two dictionary operations. A check before compiling saves work, but is only an optimization.

Alternative: one queue and one thread that applies all updates in order. Then nobody needs a lock,
but one slow pattern delays all tenants, and update() can no longer say whether it was used.
"""

import re
import threading
from collections.abc import Callable, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    pattern: str
    label: str


@dataclass(frozen=True, slots=True)
class _RuleSet:
    version: int
    rules: tuple[tuple[re.Pattern[str], str], ...]


class Classifier:
    def __init__(self, compile: Callable[[str], re.Pattern[str]] = re.compile) -> None:
        self._compile = compile
        self._sets: dict[str, _RuleSet] = {}
        self._lock = threading.Lock()

    def classify(self, tenant: str, text: str) -> str | None:
        current = self._sets.get(tenant)
        if current is None:
            return None
        return next((label for pattern, label in current.rules if pattern.search(text)), None)

    def _is_newer(self, tenant: str, version: int) -> bool:
        current = self._sets.get(tenant)
        return current is None or version > current.version

    def update(self, tenant: str, version: int, rules: Sequence[Rule]) -> bool:
        if not self._is_newer(tenant, version):
            return False
        compiled = []
        for rule in rules:
            try:
                compiled.append((self._compile(rule.pattern), rule.label))
            except re.error as error:
                raise ValueError(f"wrong pattern {rule.pattern!r}: {error}") from error
        with self._lock:
            if not self._is_newer(tenant, version):
                return False
            self._sets[tenant] = _RuleSet(version, tuple(compiled))
            return True
