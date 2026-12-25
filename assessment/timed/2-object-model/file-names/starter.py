"""Time: 20 minutes.

Symptom: on our file server, "Report.txt" and "report.TXT" are the same file. A FileName compares
them as equal, but a set of file names still has both, sometimes. And sorting a list that contains a
None by mistake gives a wrong order instead of an error.

A FileName should:

- be equal to another FileName if they differ only in upper and lower case. "STRASSE" and "straße"
  are the same, too. It is not equal to a plain string;
- work in sets and as a key: equal names are one entry;
- be sorted without regard to case. Comparing it with anything else than a FileName is a TypeError;
- keep the text as it was written, in str() and in the attribute text, and have the same repr() as
  now;
- not change: assigning to text raises AttributeError.
"""


class FileName:
    def __init__(self, text: str) -> None:
        self.text = text

    def __repr__(self) -> str:
        return f"FileName({self.text!r})"

    def __str__(self) -> str:
        return self.text

    def __eq__(self, other: object) -> bool:
        return str(other).lower() == self.text.lower()

    def __hash__(self) -> int:
        return hash(self.text)

    def __lt__(self, other: object) -> bool:
        return self.text < str(other)
