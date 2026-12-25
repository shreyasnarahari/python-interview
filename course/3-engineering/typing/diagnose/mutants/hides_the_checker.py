# rejected by: test_the_checker_still_knows_the_signature
from collections.abc import Callable
from functools import wraps
from typing import cast


class TransientError(Exception):
    pass


def retry[**P, R](function: Callable[P, R]) -> Callable[P, R]:
    @wraps(function)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        for _ in range(2):
            try:
                return cast(R, function(*args, **kwargs))
            except TransientError:
                continue
        return function(*args, **kwargs)

    return wrapper
