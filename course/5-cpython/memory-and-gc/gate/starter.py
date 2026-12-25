"""Gate: find out why service.py grows, repair it, and prove both. See brief.md."""

from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Report:
    allocated_at: str = ""
    kept_by: str = ""
    environment: str = ""
    before: list[int] = field(default_factory=list)
    after: list[int] = field(default_factory=list)
    rejected: dict[str, str] = field(default_factory=dict)


REPORT = Report()


def growing_lines(run: Callable[[], object], rounds: int = 5) -> dict[str, int]:
    raise NotImplementedError


class Service:
    def __init__(self, publish: Callable[..., str]) -> None:
        raise NotImplementedError
