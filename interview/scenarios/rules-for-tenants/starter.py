"""CI2 with new constraints: rules that arrive late, for many customers at once.

See ../../company-inspired/exercises.md.
"""

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    pattern: str
    label: str


class Classifier:
    """Classify texts with the rules of many tenants, while their rules are being replaced.

    Several threads call both methods at any time.

    - classify(tenant, text) returns the label of the first rule, in order, whose pattern is found
      in the text, or None. A tenant without rules has no matches.
    - update(tenant, version, rules) replaces all rules of a tenant. Updates can overtake each
      other on their way, and their compilation can take different times. The highest version wins,
      whenever it arrives and however long another one takes. update() returns True if these rules
      are used now, and False if a version that is as high or higher was there first.
    - If a pattern is wrong, update() raises ValueError that names it, and the old rules stay. A
      correct update with the same version can follow.
    - Compiling a pattern is slow. It happens once for each rule of an update, never in
      classify(), and never while somebody else has to wait: neither classify() nor an update of
      another version or tenant.
    - classify() sees all the rules of one version, never a mixture.

    compile is re.compile, or something that behaves like it.
    """

    def __init__(self, compile: Callable[[str], re.Pattern[str]] = re.compile) -> None:
        raise NotImplementedError

    def classify(self, tenant: str, text: str) -> str | None:
        raise NotImplementedError

    def update(self, tenant: str, version: int, rules: Sequence[Rule]) -> bool:
        raise NotImplementedError
