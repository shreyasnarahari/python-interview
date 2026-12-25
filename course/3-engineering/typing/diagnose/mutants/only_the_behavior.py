# rejected by: test_the_checker_still_knows_the_signature
from collections.abc import Callable
from functools import wraps


class TransientError(Exception):
    pass


def retry[R](function: Callable[..., R]) -> Callable[..., R]:
    @wraps(function)
    def wrapper(*args: object, **kwargs: object) -> R:
        for _ in range(2):
            try:
                return function(*args, **kwargs)
            except TransientError:
                continue
        return function(*args, **kwargs)

    return wrapper
