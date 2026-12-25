"""shelf 1.4: small notes under names. Everything without an underscore is documented."""

from abc import ABC, abstractmethod
from collections.abc import Iterator
from typing import NamedTuple


class Entry(NamedTuple):
    """One note. Many users write "for name, text in shelf"."""

    name: str
    text: str


class Backend(ABC):
    """Where the notes are kept. Users write their own subclasses."""

    @abstractmethod
    def load(self) -> dict[str, str]: ...

    @abstractmethod
    def save(self, notes: dict[str, str]) -> None: ...


class Memory(Backend):
    def __init__(self) -> None:
        self._saved: dict[str, str] = {}

    def load(self) -> dict[str, str]:
        return dict(self._saved)

    def save(self, notes: dict[str, str]) -> None:
        self._saved = dict(notes)


class Shelf:
    def __init__(self, backend: Backend) -> None:
        self._backend = backend
        self._notes = backend.load()

    def put(self, name: str, text: str) -> None:
        """Store a note. Raises ValueError if the name is empty."""
        if not name:
            raise ValueError("a note needs a name")
        self._notes[name] = text
        self._backend.save(self._notes)

    def get(self, name: str) -> str:
        """Raises KeyError if there is no such note."""
        if name not in self._notes:
            raise KeyError(name)
        return self._notes[name]

    def names(self) -> list[str]:
        """The names of all notes, in any order."""
        return list(self._notes)

    def find(self, word: str, limit: int = 10) -> list[str]:
        """The names of at most "limit" notes that contain the word, in any order."""
        return [name for name, text in self._notes.items() if word in text][:limit]

    def __iter__(self) -> Iterator[Entry]:
        return iter([Entry(name, text) for name, text in self._notes.items()])

    def __repr__(self) -> str:
        """For people who debug. The form is not documented."""
        return f"<Shelf with {len(self._notes)} notes>"
