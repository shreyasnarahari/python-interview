def square_sum(limit: int) -> int:
    """Return sum(value * value for value in range(limit))."""
    raise NotImplementedError


def process_square_sum(limit: int, workers: int = 2) -> int:
    """Compute the same result with an explicit fork ProcessPoolExecutor where supported."""
    raise NotImplementedError
