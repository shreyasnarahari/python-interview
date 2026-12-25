# rejected by: test_a_failing_call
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
            return None  # type: ignore[return-value]
        _logger.info("%s finished", function.__name__)
        return result

    return wrapper
