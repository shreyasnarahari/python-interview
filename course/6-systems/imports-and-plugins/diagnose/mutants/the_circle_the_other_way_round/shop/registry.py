"""The commands of the shop. This module is never started itself, so it exists only once."""

from collections.abc import Callable

COMMANDS: dict[str, Callable[..., str]] = {}


def register(function: Callable[..., str]) -> Callable[..., str]:
    COMMANDS[function.__name__] = function
    return function
