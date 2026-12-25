"""Gate: judge ten changes of a library, and prove which of them break somebody. See brief.md."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Verdict:
    breaking: bool
    reason: str


# One entry for each id in changes.toml.
VERDICTS: dict[str, Verdict] = {}

# One client for each breaking change. The argument is the library.
CLIENTS: dict[str, Callable[[Any], None]] = {}
