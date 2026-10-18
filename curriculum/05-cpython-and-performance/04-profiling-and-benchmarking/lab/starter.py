from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Measurements:
    samples: tuple[float, ...]


def time_calls(function: Callable[[], int], repeats: int = 5) -> Measurements:
    """Warm up once, verify deterministic results, and collect at least three samples."""
    raise NotImplementedError
