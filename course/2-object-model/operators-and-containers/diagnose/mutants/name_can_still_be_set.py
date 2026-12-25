# rejected by: test_a_tag_cannot_be_changed
class Tag:
    def __init__(self, name: str) -> None:
        self.name = name

    @property
    def _key(self) -> str:
        return self.name.lower()

    def rename(self, name: str) -> "Tag":
        return Tag(name)

    def __eq__(self, other: object) -> bool:
        return self._key == other._key if isinstance(other, Tag) else NotImplemented

    def __hash__(self) -> int:
        return hash(self._key)

    def __lt__(self, other: object) -> bool:
        return self._key < other._key if isinstance(other, Tag) else NotImplemented

    def __repr__(self) -> str:
        return f"Tag({self.name!r})"
