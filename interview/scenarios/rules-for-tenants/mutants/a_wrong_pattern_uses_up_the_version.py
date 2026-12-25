# rejected by: test_a_wrong_pattern_changes_nothing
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
                old = self._sets.get(tenant)
                self._sets[tenant] = _RuleSet(version, old.rules if old else ())
                raise ValueError(f"wrong pattern {rule.pattern!r}: {error}") from error
        with self._lock:
            if not self._is_newer(tenant, version):
                return False
            self._sets[tenant] = _RuleSet(version, tuple(compiled))
            return True
