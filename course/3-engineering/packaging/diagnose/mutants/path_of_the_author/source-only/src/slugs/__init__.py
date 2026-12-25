"""Turn a title into a part of a URL: "slugs 'Hello World'" prints "hello-world"."""

import sys

from slugs.textutils import words


def main() -> None:
    print("-".join(words(sys.argv[1])))
