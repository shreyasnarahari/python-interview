from collections.abc import Callable


def trace[**P, R](function: Callable[P, R]) -> Callable[P, R]:
    """Return a signature-preserving wrapper that forwards all calls unchanged."""
    raise NotImplementedError
