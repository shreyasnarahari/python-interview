# rejected by: test_the_verdicts_are_right
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Verdict:
    breaking: bool
    reason: str


VERDICTS = {
    "error-class": Verdict(
        False, "Every handler for KeyError also catches the subclass, and str() is the same."
    ),
    "entry-date": Verdict(
        True, "A default helps those who create an Entry, not those who unpack one into two names."
    ),
    "backend-close": Verdict(
        True, "Users have subclasses of Backend. Without close(), these can no longer be created."
    ),
    "overwrite": Verdict(
        False, "The argument is optional, can only be given by name, and its default does the same."
    ),
    "empty-name": Verdict(
        True, "ValueError was documented, and TypeError is not a subclass of it. Handlers miss it."
    ),
    "names-iterator": Verdict(
        True, "A list has a length, an index, and can be read twice. An iterator has none of these."
    ),
    "find-keyword": Verdict(
        True, "find('word', 5) was a documented way to call it, and is a TypeError now."
    ),
    "find-case": Verdict(
        True, "The same call returns more names. No error shows it, which makes it the worst kind."
    ),
    "iteration-order": Verdict(
        True, "The order was never promised. Sorted is one of the orders that were always allowed."
    ),
    "repr": Verdict(
        False, "The docstring says that the form is not documented, so no program may depend on it."
    ),
}


def _shelf(library: Any, **notes: str) -> Any:
    shelf = library.Shelf(library.Memory())
    for name, text in notes.items():
        shelf.put(name, text)
    return shelf


def _unpacks_entries(library: Any) -> None:
    found = {name: text for name, text in _shelf(library, a="one", b="two")}
    assert found == {"a": "one", "b": "two"}


def _has_its_own_backend(library: Any) -> None:
    class Log(library.Backend):  # type: ignore[misc]
        def load(self) -> dict[str, str]:
            return {"a": "one"}

        def save(self, notes: dict[str, str]) -> None:
            pass

    assert library.Shelf(Log()).get("a") == "one"


def _asks_again_for_a_name(library: Any) -> None:
    shelf = _shelf(library)
    for name in ("", "good"):
        try:
            shelf.put(name, "text")
        except ValueError:
            continue
    assert shelf.get("good") == "text"


def _counts_the_names(library: Any) -> None:
    assert len(_shelf(library, a="one", b="two").names()) == 2


def _gives_the_limit_by_position(library: Any) -> None:
    assert len(_shelf(library, a="x", b="x", c="x").find("x", 2)) == 2


def _looks_for_a_person(library: Any) -> None:
    shelf = _shelf(library, a="Mark called", b="mark this page")
    assert shelf.find("Mark") == ["a"]


def _depends_on_the_order(library: Any) -> None:
    assert [entry[0] for entry in _shelf(library, b="two", a="one")] == ["b", "a"]


CLIENTS: dict[str, Callable[[Any], None]] = {
    "entry-date": _unpacks_entries,
    "iteration-order": _depends_on_the_order,
    "backend-close": _has_its_own_backend,
    "empty-name": _asks_again_for_a_name,
    "names-iterator": _counts_the_names,
    "find-keyword": _gives_the_limit_by_position,
    "find-case": _looks_for_a_person,
}
