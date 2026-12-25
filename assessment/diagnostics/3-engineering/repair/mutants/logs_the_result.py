# rejected by: test_a_successful_call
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
        _logger.info("%s finished: %s", function.__name__, result)
        return result

    return wrapper
