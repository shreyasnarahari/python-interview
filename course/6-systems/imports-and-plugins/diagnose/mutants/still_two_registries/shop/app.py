"""The command. Every module that has commands registers them in shop.registry."""

import sys
from collections.abc import Callable

COMMANDS: dict[str, Callable[..., str]] = {}


def register(function: Callable[..., str]) -> Callable[..., str]:
    COMMANDS[function.__name__] = function
    return function


__all__ = ["COMMANDS", "main", "register"]


def main(arguments: list[str]) -> int:
    import shop.reports  # noqa: F401  registers its commands

    name, *rest = arguments or ["commands"]
    if name == "commands":
        print(" ".join(sorted(COMMANDS)))
        return 0
    if name not in COMMANDS:
        print(f"unknown command {name!r}, choose one of: {' '.join(sorted(COMMANDS))}")
        return 2
    print(COMMANDS[name](*rest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
