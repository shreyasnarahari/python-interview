from collections import Counter
from functools import cache
from importlib.resources import files


@cache
def _stopwords() -> frozenset[str]:
    text = files("textstats").joinpath("stopwords.txt").read_text(encoding="utf-8")
    return frozenset(text.split())


def _words(text: str) -> list[str]:
    stripped = (word.strip(".,;:!?\"'()") for word in text.lower().split())
    return [word for word in stripped if word]


def top_words(text: str, count: int = 10) -> list[tuple[str, int]]:
    """Return the most frequent words with their counts, without very common words."""
    counts = Counter(word for word in _words(text) if word not in _stopwords())
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:count]


def longest_words(text: str, limit: int = 10) -> list[str]:
    """Return the longest different words. Words of the same length are in alphabetical order."""
    return sorted(set(_words(text)), key=lambda word: (-len(word), word))[:limit]
