import multiprocessing
from concurrent.futures import ProcessPoolExecutor


def _square(value: int) -> int:
    return value * value


def square_sum(limit: int) -> int:
    if limit < 0:
        raise ValueError("limit must be nonnegative")
    return sum(_square(value) for value in range(limit))


def process_square_sum(limit: int, workers: int = 2) -> int:
    if limit < 0 or workers < 1:
        raise ValueError("limit must be nonnegative and workers positive")
    context = multiprocessing.get_context("fork")
    with ProcessPoolExecutor(max_workers=workers, mp_context=context) as pool:
        return sum(pool.map(_square, range(limit)))
