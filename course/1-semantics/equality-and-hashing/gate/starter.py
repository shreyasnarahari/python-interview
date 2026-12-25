"""Gate: a key for any JSON document. See brief.md."""

from collections.abc import Hashable
from typing import Any


def freeze(document: Any) -> Hashable:
    raise NotImplementedError


def thaw(key: Hashable) -> Any:
    raise NotImplementedError
