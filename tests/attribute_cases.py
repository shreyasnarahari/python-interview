"""Attributes of every kind, and random classes that contain them, for the lookup contracts."""

from __future__ import annotations

import ast
from collections.abc import Callable
from typing import Any

from hypothesis import strategies as st


class _Get:
    def __init__(self, label: str) -> None:
        self.label = label

    def __get__(self, instance: object, owner: type | None = None) -> object:
        return ("got from", self.label, instance, owner)


class _Set:
    def __init__(self, label: str) -> None:
        self.label = label

    def __set__(self, instance: object, value: object) -> None:
        raise AttributeError("read-only")


class _Delete:
    def __init__(self, label: str) -> None:
        self.label = label

    def __delete__(self, instance: object) -> None:
        raise AttributeError("read-only")


class _GetSet(_Get, _Set):
    pass


class _GetDelete(_Get, _Delete):
    pass


def _function(label: str) -> Callable[..., object]:
    def method(*_: object) -> str:
        return label

    return method


KINDS: dict[str, Callable[[str], object]] = {
    "plain value": lambda label: f"value of {label}",
    "None": lambda _: None,
    "function": _function,
    "class method": lambda label: classmethod(_function(label)),
    "property": lambda label: property(lambda instance: ("property", label, instance)),
    "get": _Get,
    "set": _Set,
    "delete": _Delete,
    "get and set": _GetSet,
    "get and delete": _GetDelete,
}

# What one class in a hierarchy says about "x", and whether it has a __getattr__.
contents = st.tuples(st.sampled_from([None, None, *KINDS]), st.sampled_from([False, False, True]))
hierarchies = st.lists(st.tuples(contents, st.integers(0, 3)), min_size=1, max_size=4)


def namespace(label: str, kind: str | None, has_hook: bool) -> dict[str, Any]:
    names: dict[str, Any] = {} if kind is None else {"x": KINDS[kind](label)}
    if has_hook:

        def __getattr__(self: object, name: str) -> object:
            if name != "x":
                raise AttributeError(name)
            return ("fallback", label)

        names["__getattr__"] = __getattr__
    return names


def build_class(
    shape: list[tuple[tuple[str | None, bool], int]],
    prefix: str,
    root: type,
    **options: Any,
) -> Any:
    """Create one class per entry, each with one or two of the earlier ones as its bases."""
    classes = [root]
    for index, ((kind, has_hook), other) in enumerate(shape):
        label = f"{prefix}{index}"
        bases = (classes[-1], classes[other % len(classes)])
        make = type(classes[-1]) if root is type else options.get("metaclass", type)
        try:
            new = make(label, bases, namespace(label, kind, has_hook))
        except TypeError:  # these bases have no consistent order, so use one of them
            new = make(label, bases[:1], namespace(label, kind, has_hook))
        classes.append(new)
    return classes[-1]


def outcome(function: Callable[[], object]) -> tuple[str, object]:
    try:
        return ("value", function())
    except AttributeError:
        return ("AttributeError", None)


def shortcuts(path: str) -> set[str]:
    """Names in a submission that would let Python do the lookup."""
    forbidden = {"getattr", "hasattr", "eval", "exec", "inspect", "operator", "__getattribute__"}
    tree = ast.parse(open(path, encoding="utf-8").read())
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    names |= {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    names |= {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import | ast.ImportFrom)
        for alias in node.names
    }
    return names & forbidden
