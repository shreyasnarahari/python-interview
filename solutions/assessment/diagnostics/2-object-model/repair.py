"""Reference for the diagnostic of stage 2.

The list in the class was shared by all versions. __eq__ without __hash__ removed the hash, and it
failed for objects without parts. A property without a setter makes an attribute read-only.
"""


class Version:
    __slots__ = ("_parts",)

    def __init__(self, text: str) -> None:
        self._parts = tuple(int(part) for part in text.split("."))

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
        return self._parts < other._parts if isinstance(other, Version) else NotImplemented
