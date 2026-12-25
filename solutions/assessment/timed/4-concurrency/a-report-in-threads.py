"""Reference for a-report-in-threads.

submit() returns a future, and an error in a job lives only there. Nobody looked, so nobody knew.

"result.get(key) + number" and the assignment are two steps, and another thread can come in between.
The repair is not a lock: the jobs return what they have read, and a single thread adds it up. What
is not shared needs no protection.
"""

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
            error.add_note(f"while reading {name}")
            errors.append(error)
            continue
        for key, number in future.result().items():
            result[key] = result.get(key, 0) + number
    if errors:
        raise ExceptionGroup(f"{len(errors)} files could not be read", errors)
    return result
