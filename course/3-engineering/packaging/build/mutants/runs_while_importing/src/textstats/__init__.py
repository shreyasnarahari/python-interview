"""Count the words of a text."""

import sys
from importlib.metadata import version

from textstats.words import top_words

__all__ = ["__version__", "top_words"]
__version__ = version("textstats")

if len(sys.argv) > 1:
    print(top_words(sys.argv[1]))
