"""Gate: new versions of a document that share what has not changed. See brief.md."""

from collections.abc import Callable
from typing import Any


def produce[D](document: D, change: Callable[[Any], object]) -> D:
    raise NotImplementedError
