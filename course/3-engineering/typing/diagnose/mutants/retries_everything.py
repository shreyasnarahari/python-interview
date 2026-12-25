# rejected by: test_other_errors_are_not_retried
from collections.abc import Callable
from functools import wraps


class TransientError(Exception):
    pass


def retry[**P, R](function: Callable[P, R]) -> Callable[P, R]:
    @wraps(function)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        for _ in range(2):
            try:
                return function(*args, **kwargs)
            except Exception:
                continue
        return function(*args, **kwargs)

    return wrapper
