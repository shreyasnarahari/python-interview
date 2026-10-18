from collections.abc import Callable


def make_counter(start: int = 0) -> Callable[[], int]:
    value = start

    def increment() -> int:
        nonlocal value
        value += 1
        return value

    return increment
