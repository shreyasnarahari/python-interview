"""Count the words of a text."""

from importlib.metadata import version

from textstats.words import top_words

__all__ = ["__version__", "top_words"]
__version__ = version("textstats")
