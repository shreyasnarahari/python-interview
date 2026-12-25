# rejected by: test_unfinished_rules_are_never_used
# rejected by: test_an_invalid_rule_changes_nothing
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


class Classifier:
    def __init__(self) -> None:
        self._writing = threading.Lock()
        self._version = 0
        self._rules: list[tuple[re.Pattern[str], str]] = []

    def classify(self, text: str) -> str | None:
        return self.classify_many([text])[1][0]

    def classify_many(self, texts: Iterable[str]) -> tuple[int, list[str | None]]:
        rules = tuple(self._rules)
        return self._version, [
            next((label for pattern, label in rules if pattern.search(text)), None)
            for text in texts
        ]

    def replace_rules(self, rules: Iterable[Rule]) -> int:
        with self._writing:
            self._rules.clear()
            for index, rule in enumerate(rules):
                try:
                    self._rules.append((re.compile(rule.pattern), rule.label))
                except re.error as error:
                    raise InvalidRuleError(index, rule.pattern) from error
            self._version += 1
            return self._version
