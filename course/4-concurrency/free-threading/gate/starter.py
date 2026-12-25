"""Gate: audit metrics.py for threads, and prove every finding. See brief.md."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol


class Lab(Protocol):
    def new(self) -> Any:
        """Create a Metrics object."""

    def interleave[T](self, action: Callable[[], object], other: Callable[[], T]) -> list[T]:
        """Run action(), and other() in a second thread before each of its lines."""


@dataclass(frozen=True)
class Finding:
    needs_lock: bool
    reason: str


# One entry for each public method of Metrics.
AUDIT: dict[str, Finding] = {}

# One proof for each method that needs a lock.
PROOFS: dict[str, Callable[[Lab], None]] = {}
