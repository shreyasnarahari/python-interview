"""Symptom: since we put @retry on our functions, the editor completes nothing, wrong calls reach
production, and a failed upload looks like a successful one that returned None.

retry(function) should:

- call function again when it raises TransientError, up to 3 attempts in total;
- raise the last TransientError if all attempts fail;
- let every other exception through at once;
- return exactly what function returns, also if that is None;
- keep the name and the docstring;
- keep the exact parameters and the return type of function for the type checker. A strict checker
  must reject every call that it would reject without @retry. Do not use Any, cast() or
  "# type: ignore".

Before you change anything, write a function that may legitimately return None, and try to tell
its success from a failure. Then ask the checker with reveal_type() what is left of a decorated
function.
"""

from collections.abc import Callable
from functools import wraps


class TransientError(Exception):
    pass


def retry[R](function: Callable[..., R]) -> Callable[..., R | None]:
    @wraps(function)
    def wrapper(*args: object, **kwargs: object) -> R | None:
        for _ in range(3):
            try:
                return function(*args, **kwargs)
            except TransientError:
                pass
        return None

    return wrapper
