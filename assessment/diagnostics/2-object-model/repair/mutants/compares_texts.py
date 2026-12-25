# rejected by: test_order
class Version:
    __slots__ = ("_parts", "_text")

    def __init__(self, text: str) -> None:
        self._parts = tuple(int(part) for part in text.split("."))
        self._text = text

    @property
    def parts(self) -> tuple[int, ...]:
        return self._parts

    @property
    def major(self) -> int:
        return self._parts[0]

    def __eq__(self, other: object) -> bool:
        return self._parts == other._parts if isinstance(other, Version) else NotImplemented

    def __hash__(self) -> int:
        return hash(self._parts)

    def __lt__(self, other: object) -> bool:
        return self._text < other._text if isinstance(other, Version) else NotImplemented
