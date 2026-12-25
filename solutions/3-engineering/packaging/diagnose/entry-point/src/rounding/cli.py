"""The command: "rounding 1.23" prints "1.25"."""

import sys


def main() -> None:
    print(f"{round(float(sys.argv[1]) * 20) / 20:.2f}")
