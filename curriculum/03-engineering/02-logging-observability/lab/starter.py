import logging
from collections.abc import Iterable


def summarize(values: Iterable[int], logger: logging.Logger | None = None) -> int:
    """Sum nonnegative values and log only count and total at INFO level."""
    raise NotImplementedError
