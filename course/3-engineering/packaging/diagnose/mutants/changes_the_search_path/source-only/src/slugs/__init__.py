"""Turn a title into a part of a URL: "slugs 'Hello World'" prints "hello-world"."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2]))
from textutils import words  # noqa: E402


def main() -> None:
    print("-".join(words(sys.argv[1])))
