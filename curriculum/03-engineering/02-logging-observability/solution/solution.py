import logging
from collections.abc import Iterable


def summarize(values: Iterable[int], logger: logging.Logger | None = None) -> int:
    active_logger = logger or logging.getLogger(__name__)
    total = 0
    count = 0
    for value in values:
        if value < 0:
            raise ValueError("values must be nonnegative")
        total += value
        count += 1
    active_logger.info("summary complete count=%d total=%d", count, total)
    return total
