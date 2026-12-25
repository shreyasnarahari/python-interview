# rejected by: test_the_last_error_is_raised
from collections.abc import Callable
from functools import wraps


class TransientError(Exception):
    pass


def retry[**P, R](function: Callable[P, R]) -> Callable[P, R]:
    @wraps(function)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        for _ in range(3):
            try:
                return function(*args, **kwargs)
            except TransientError:
                continue
        return function(*args, **kwargs)

    return wrapper
