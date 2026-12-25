"""Reference for file-names.

Equal objects need equal hashes. Here, equality ignored the case and the hash did not, so a set
found "Report.txt" only if both hashes happened to lead to the same place.

str(other) makes everything comparable, None included. NotImplemented says "ask the other one", and
if nobody knows an answer, Python raises the TypeError. total_ordering() adds the other three
operators.

One key for all four methods is what keeps them consistent. casefold() is made for comparing texts;
lower() leaves "ß" alone.
"""

from functools import total_ordering


@total_ordering
class FileName:
    __slots__ = ("_key", "_text")

    def __init__(self, text: str) -> None:
        self._text = text
        self._key = text.casefold()

    @property
    def text(self) -> str:
        return self._text

    def __repr__(self) -> str:
        return f"FileName({self._text!r})"

    def __str__(self) -> str:
        return self._text

    def __eq__(self, other: object) -> bool:
        return self._key == other._key if isinstance(other, FileName) else NotImplemented

    def __hash__(self) -> int:
        return hash(self._key)

    def __lt__(self, other: object) -> bool:
        return self._key < other._key if isinstance(other, FileName) else NotImplemented
