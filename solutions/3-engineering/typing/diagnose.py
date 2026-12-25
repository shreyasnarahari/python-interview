"""Reference for typing/diagnose.

Two defects that hide each other:

1. "Callable[..., R]" says "any arguments". From then on, the checker accepts every call.
2. Falling out of the loop returns None. "R | None" describes that honestly, but a caller cannot
   tell this None from a result. The last error, with its reason, is gone.

A parameter specification (**P) stands for all parameters of the function, with their names,
kinds and defaults. The wrapper takes the same ones and passes them on.

The checker cannot know that the loop always ends in return or raise. Writing the last attempt
after the loop says the same without an unreachable line.
"""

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
            except TransientError:
                continue
        return function(*args, **kwargs)

    return wrapper
