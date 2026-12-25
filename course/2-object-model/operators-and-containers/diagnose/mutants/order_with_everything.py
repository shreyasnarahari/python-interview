# rejected by: test_order_with_other_types_is_an_error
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
        return hash(self._key)

    def __lt__(self, other: object) -> bool:
        return isinstance(other, Tag) and self._key < other._key

    def __repr__(self) -> str:
        return f"Tag({self._name!r})"
