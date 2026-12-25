# rejected by: test_name_and_docstring
import logging
from collections.abc import Callable

_logger = logging.getLogger("calls")


def logged[**P, R](function: Callable[P, R]) -> Callable[P, R]:
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            result = function(*args, **kwargs)
        except Exception:
            _logger.exception("%s failed", function.__name__)
            raise
        _logger.info("%s finished", function.__name__)
        return result

    return wrapper
