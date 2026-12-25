# rejected by: test_a_draft_that_somebody_kept
from collections.abc import Callable
from typing import Any


def _copy(value: Any) -> Any:
    if type(value) is dict:
        return {key: _copy(item) for key, item in value.items()}
    if type(value) is list:
        return [_copy(item) for item in value]
    return value


def _share(old: Any, new: Any) -> Any:
    """Return old if new has the same content, and otherwise a copy of new that shares parts."""
    if type(new) is dict:
        known = old if type(old) is dict else {}
        fresh = {key: _share(known.get(key), item) for key, item in new.items()}
        same = type(old) is dict and fresh.keys() == old.keys()
        return old if same and all(fresh[key] is old[key] for key in fresh) else fresh
    if type(new) is list:
        known_items = old if type(old) is list else []
        items = [
            _share(known_items[index], item) if index < len(known_items) else item
            for index, item in enumerate(new)
        ]
        same = type(old) is list and len(items) == len(old)
        if same and all(a is b for a, b in zip(items, old, strict=True)):
            return old
        new[:] = items
        return new
    # A nan that was not touched is still the same object, although it is not equal to itself.
    return old if type(new) is type(old) and new == old else new


def produce[D](document: D, change: Callable[[Any], object]) -> D:
    draft = _copy(document)
    change(draft)
    result: D = _share(document, draft)
    return result
