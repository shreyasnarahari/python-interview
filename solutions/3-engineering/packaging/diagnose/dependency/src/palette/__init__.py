"""Show the parts of a color: "palette ff8000" prints "255 128 0"."""

import sys

import tinycolor


def main() -> None:
    print(*tinycolor.parse(sys.argv[1]))
