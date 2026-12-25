# rejected by: test_errors_are_shown
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor


def totals(
    names: Sequence[str], read: Callable[[str], dict[str, int]], workers: int = 4
) -> dict[str, int]:
    with ThreadPoolExecutor(workers) as pool:
        futures = [pool.submit(read, name) for name in names]
    result: dict[str, int] = {}
    errors = []
    for name, future in zip(names, futures, strict=True):
        error = future.exception()
        if isinstance(error, Exception):
            error.add_note("while reading a file")
            errors.append(error)
            continue
        for key, number in future.result().items():
            result[key] = result.get(key, 0) + number
    if errors:
        raise ExceptionGroup(f"{len(errors)} files could not be read", errors)
    return result
