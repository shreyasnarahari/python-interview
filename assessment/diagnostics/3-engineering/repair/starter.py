"""Repair logged(), a decorator that writes a line for each call of a function.

- The decorated function returns what the function returns, and raises what it raises.
- It keeps the name and the docstring of the function.
- A call that succeeds gives one line with the level INFO: "NAME finished". A call that fails gives
  one line with the level ERROR, "NAME failed", with the exception attached (exc_info).
- Arguments and results can be private. They must not appear in the message.
- The lines go to the logger "calls", and this module does not configure logging.
"""

import logging
from collections.abc import Callable
from typing import Any

logging.basicConfig(level=logging.INFO)


def logged(function: Callable[..., Any]) -> Callable[..., Any]:
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            result = function(*args, **kwargs)
            logging.info(f"{function.__name__} finished: {args} {kwargs} -> {result}")
            return result
        except Exception as error:
            logging.error(f"{function.__name__} failed: {error}")

    return wrapper
