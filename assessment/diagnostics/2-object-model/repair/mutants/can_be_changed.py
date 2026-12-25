# rejected by: test_versions_cannot_be_changed
class Version:
    def __init__(self, text: str) -> None:
        self._parts = tuple(int(part) for part in text.split("."))
        self.major = self._parts[0]

    @property
    def parts(self) -> tuple[int, ...]:
        return self._parts

    def __eq__(self, other: object) -> bool:
        return self._parts == other._parts if isinstance(other, Version) else NotImplemented

    def __hash__(self) -> int:
        return hash(self._parts)

    def __lt__(self, other: object) -> bool:
        return self._parts < other._parts if isinstance(other, Version) else NotImplemented
