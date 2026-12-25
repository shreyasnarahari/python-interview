"""Reference for the diagnostic of stage 3.

The old version returned None after an error, logged private data, changed the configuration of the
whole program at the import, and lost the name, the docstring and the types of the function.
"""

import logging
from collections.abc import Callable
from functools import wraps

_logger = logging.getLogger("calls")


def logged[**P, R](function: Callable[P, R]) -> Callable[P, R]:
    @wraps(function)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            result = function(*args, **kwargs)
        except Exception:
            _logger.exception("%s failed", function.__name__)
            raise
        _logger.info("%s finished", function.__name__)
        return result

    return wrapper
