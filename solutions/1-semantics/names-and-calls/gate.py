"""Reference for names-and-calls/gate.

Three steps: copy everything, let change() work on the copy, then walk through old and new side by
side and keep the old object wherever the content is the same.

copy.deepcopy() is not right for the first step. It notices that one list is in two places and
keeps them connected in the copy. The second walk builds new containers instead of using those of
the draft, so nobody outside has a reference to them.

Sharing makes "has this part changed?" a question for "is", which takes no time however large the
part is. The cost here is a walk through the whole document. Libraries for this purpose copy each
part only when it is changed for the first time, which needs draft objects of their own.
"""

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
            _share(known_items[index] if index < len(known_items) else None, item)
            for index, item in enumerate(new)
        ]
        same = type(old) is list and len(items) == len(old)
        return old if same and all(a is b for a, b in zip(items, old, strict=True)) else items
    # A nan that was not touched is still the same object, although it is not equal to itself.
    return old if type(new) is type(old) and new == old else new


def produce[D](document: D, change: Callable[[Any], object]) -> D:
    draft = _copy(document)
    change(draft)
    result: D = _share(document, draft)
    return result
