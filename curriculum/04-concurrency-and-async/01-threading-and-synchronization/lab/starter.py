class LockedCounter:
    """Thread-safe counter with atomic increment and snapshot operations."""

    def __init__(self) -> None:
        self._count = 0

    def increment(self) -> None:
        raise NotImplementedError

    @property
    def value(self) -> int:
        raise NotImplementedError
