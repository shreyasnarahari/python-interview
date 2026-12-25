"""The command. Every module that has commands registers them in shop.registry."""

import sys

from shop import registry


def main(arguments: list[str]) -> int:
    import shop.reports  # noqa: F401  registers its commands

    name, *rest = arguments or ["commands"]
    if name == "commands":
        print(" ".join(sorted(registry.COMMANDS)))
        return 0
    if name not in registry.COMMANDS:
        print(f"unknown command {name!r}, choose one of: {' '.join(sorted(registry.COMMANDS))}")
        return 2
    print(registry.COMMANDS[name](*rest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
