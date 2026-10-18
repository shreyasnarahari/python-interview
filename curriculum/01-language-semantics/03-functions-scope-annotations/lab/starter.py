from collections.abc import Callable


def make_counter(start: int = 0) -> Callable[[], int]:
    """Return a zero-argument function that increments its own state on each call."""
    raise NotImplementedError
