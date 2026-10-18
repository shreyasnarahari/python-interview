import logging
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType

from streamlog.models import Event, Level


@dataclass(frozen=True, slots=True)
class Summary:
    total: int
    counts: Mapping[str, int]


def summarize(events: Iterable[Event], logger: logging.Logger | None = None) -> Summary:
    active_logger = logger or logging.getLogger(__name__)
    counts = {level.value: 0 for level in Level}
    total = 0
    for event in events:
        counts[event.level.value] += 1
        total += 1
    active_logger.info("stream summary complete events=%d", total)
    return Summary(total=total, counts=MappingProxyType(counts))


def render_summary(summary: Summary) -> str:
    lines = [f"total={summary.total}"]
    lines.extend(f"{level.value}={summary.counts[level.value]}" for level in Level)
    return "\n".join(lines) + "\n"
