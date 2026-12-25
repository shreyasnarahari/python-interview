import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from textstats.words import longest_words, top_words


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="textstats", description="Count the words of texts.")
    parser.add_argument("files", nargs="*", type=Path, metavar="FILE")
    parser.add_argument("--top", type=int, default=10, metavar="N", help="words for each file")
    parser.add_argument("--longest", action="store_true", help="show the longest words instead")
    options = parser.parse_args(arguments)
    try:
        texts = [path.read_text(encoding="utf-8") for path in options.files]
    except OSError as error:
        print(f"textstats: {error.filename}: {error.strerror}", file=sys.stderr)
        return 1
    for text in texts or [sys.stdin.read()]:
        if options.longest:
            print(*longest_words(text, options.top), sep="\n")
        else:
            for word, count in top_words(text, options.top):
                print(word, count)
    return 0
