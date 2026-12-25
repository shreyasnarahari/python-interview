# rejected by: test_each_pattern_is_compiled_once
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
        self._raw: dict[str, list[tuple[str, str]]] = {}

    def classify(self, tenant: str, text: str) -> str | None:
        current = self._sets.get(tenant)
        if current is None:
            return None
        raw = self._raw.get(tenant, [])
        return next((label for pattern, label in raw if self._compile(pattern).search(text)), None)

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
            self._raw[tenant] = [(p.pattern, label) for p, label in compiled]
            return True
