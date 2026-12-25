# rejected by: test_no_number_is_lost
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor


def totals(
    names: Sequence[str], read: Callable[[str], dict[str, int]], workers: int = 4
) -> dict[str, int]:
    with ThreadPoolExecutor(workers) as pool:
        result: dict[str, int] = {}

        def add(name: str) -> dict[str, int]:
            for key, number in read(name).items():
                result[key] = result.get(key, 0) + number
            return {}

        futures = [pool.submit(add, name) for name in names]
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
