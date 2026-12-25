"""Repair Version. It was meant for a list of releases.

Version("1.10") should:

- keep the numbers of this one version in "parts", as the tuple (1, 10);
- be equal to another Version with the same parts, and be usable in a set and as a key;
- sort by its numbers, so 1.9 comes before 1.10;
- be equal to nothing else, and refuse to be sorted together with anything else (TypeError);
- have a read-only attribute "major", the first number. A Version cannot be changed: setting
  "parts" or "major" raises AttributeError.
"""


class Version:
    parts: list[int] = []

    def __init__(self, text: str) -> None:
        for part in text.split("."):
            self.parts.append(int(part))
        self.major = self.parts[0]

    def __eq__(self, other: object) -> bool:
        return self.parts == other.parts  # type: ignore[attr-defined, no-any-return]

    def __lt__(self, other: "Version") -> bool:
        return self.parts < other.parts
