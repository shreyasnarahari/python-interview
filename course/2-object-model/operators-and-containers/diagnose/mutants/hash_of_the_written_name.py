# rejected by: test_equal_tags_are_one_element
class Tag:
    __slots__ = ("_name",)

    def __init__(self, name: str) -> None:
        self._name = name

    @property
    def name(self) -> str:
        return self._name

    @property
    def _key(self) -> str:
        return self._name.lower()

    def rename(self, name: str) -> "Tag":
        return Tag(name)

    def __eq__(self, other: object) -> bool:
        return self._key == other._key if isinstance(other, Tag) else NotImplemented

    def __hash__(self) -> int:
        return hash(self._name)

    def __lt__(self, other: object) -> bool:
        return self._key < other._key if isinstance(other, Tag) else NotImplemented

    def __repr__(self) -> str:
        return f"Tag({self._name!r})"
