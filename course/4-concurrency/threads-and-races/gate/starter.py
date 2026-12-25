"""Gate: replace the rules while they are in use. brief.md states what must hold."""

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
    def classify(self, text: str) -> str | None:
        raise NotImplementedError

    def classify_many(self, texts: Iterable[str]) -> tuple[int, list[str | None]]:
        raise NotImplementedError

    def replace_rules(self, rules: Iterable[Rule]) -> int:
        raise NotImplementedError
