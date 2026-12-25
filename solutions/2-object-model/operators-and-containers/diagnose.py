"""Reference for operators-and-containers/diagnose.

1. The set filed the tag under the hash of its old name. After the change, it looks in another
   place. The repair is to make the state behind __hash__ unchangeable.
2. __eq__ ignores the case and __hash__ does not. Equal objects must have equal hashes, so both
   must use the same key.
3. "return False" is an answer: Python does not ask the other side any more. NotImplemented means
   "I don't know". For "<", Python then raises TypeError if the other side does not know either.

One property provides the key for all three methods, so they cannot drift apart again.
"""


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
        return self._key < other._key if isinstance(other, Tag) else NotImplemented

    def __repr__(self) -> str:
        return f"Tag({self._name!r})"
