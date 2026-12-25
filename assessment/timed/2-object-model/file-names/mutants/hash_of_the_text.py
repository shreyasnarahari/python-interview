# rejected by: test_the_same_file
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
        return hash(self._text)

    def __lt__(self, other: object) -> bool:
        return self._key < other._key if isinstance(other, FileName) else NotImplemented
