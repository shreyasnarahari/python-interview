"""Three symptoms from an application that groups articles by tags.

1. "I renamed a tag. Now `tag in tags` is False, but the tag is there when I print the set."
2. "The set contains Python and python. They are equal, so how can both be in there?"
3. "Our tests compare with unittest.mock.ANY, which should be equal to everything. It works in
   one direction only. And sorting a list that contains a number by mistake gives nonsense
   instead of an error."

A Tag should:

- never change. rename() returns a new Tag and leaves the old one alone. Setting "name" raises
  AttributeError;
- be equal to another Tag whose name differs only in upper and lower case, and behave as one
  element with it in a set;
- keep its name as it was written, in "name" and in repr(), such as Tag('Python');
- sort by name, again without looking at the case;
- leave the comparison with other types to the other side. If nobody knows an answer, == gives
  False and < raises TypeError.
"""


class Tag:
    def __init__(self, name: str) -> None:
        self.name = name

    def rename(self, name: str) -> "Tag":
        self.name = name
        return self

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Tag):
            return False
        return self.name.lower() == other.name.lower()

    def __hash__(self) -> int:
        return hash(self.name)

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Tag):
            return False
        return self.name.lower() < other.name.lower()

    def __repr__(self) -> str:
        return f"Tag({self.name!r})"
