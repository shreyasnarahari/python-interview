"""Count the words of a text."""

from importlib.metadata import version

from textstats.words import longest_words, top_words

__all__ = ["__version__", "longest_words", "top_words"]
__version__ = version("textstats")
