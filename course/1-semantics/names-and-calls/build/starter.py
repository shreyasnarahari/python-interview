"""Three functions that have to know exactly who shares which object."""

from collections.abc import Callable, Iterable, Mapping
from typing import Any


class _Remove:
    def __repr__(self) -> str:
        return "REMOVE"


REMOVE = _Remove()


def merge(base: Mapping[str, Any], changes: Mapping[str, Any]) -> dict[str, Any]:
    """Return the settings of base with some changes.

    merge({"db": {"host": "a", "port": 1}}, {"db": {"port": 2}})
        gives {"db": {"host": "a", "port": 2}}

    - If both have a dict under the same key, these are merged in the same way. In all other
      cases, the value from changes replaces the one from base, also if it is None.
    - A key with the value REMOVE is missing in the result, on every level.
    - The keys of base come first, in their order, then the new ones.
    - Neither base nor changes is modified. The result shares no dict and no list with them, at
      any depth. All other objects are shared, because they may not be possible to copy.
    """
    raise NotImplementedError


def make_history[T](
    limit: int, start: Iterable[T] = ()
) -> tuple[Callable[[T], None], Callable[[], T], Callable[[], list[T]]]:
    """Return three functions (record, undo, entries) that share one private history.

    - The history begins with the items of start, and does not depend on start afterwards.
    - record(item) adds an item. If there are more than limit items, the oldest is forgotten.
    - undo() removes the latest item and returns it, or raises IndexError if there is none.
    - entries() returns the items from the oldest to the latest. Changing this list does not
      change the history.
    - Each call of make_history() starts a history of its own.
    """
    raise NotImplementedError


def call_with[R](function: Callable[..., R], values: Mapping[str, Any]) -> R:
    """Call a function with those of the values that it can take, by the names of its parameters.

    values = {"user": "ada", "db": connection, "debug": True}
    call_with(lambda user, *, debug=False: ..., values)      # gets user and debug

    - It works for every kind of parameter, also for those that can only be passed by position.
    - A parameter with a default that is not in values keeps its default.
    - A function with **options gets all the values that no other parameter takes. *args gets
      nothing.
    - If parameters without a default are missing in values, raise TypeError with the names of
      all of them, and do not call the function.
    - A TypeError that the function raises itself reaches the caller unchanged.
    """
    raise NotImplementedError
