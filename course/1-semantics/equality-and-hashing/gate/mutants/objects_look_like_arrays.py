# rejected by: test_documents_that_look_alike
import math
from collections.abc import Hashable
from typing import Any


def freeze(document: Any) -> Hashable:
    match document:
        case bool():
            return ("bool", document)
        case None | str() | int():
            return document
        case float():
            if not math.isfinite(document):
                raise ValueError(f"{document} is not a JSON number")
            return document
        case list():
            return tuple(freeze(item) for item in document)
        case dict():
            if not all(isinstance(name, str) for name in document):
                raise TypeError("the names in a JSON object must be texts")
            return tuple(sorted(((n, freeze(v)) for n, v in document.items()), key=lambda m: m[0]))
    raise TypeError(f"{type(document).__name__} is not a JSON type")


def thaw(key: Hashable) -> Any:
    if isinstance(key, tuple):
        return [thaw(item) for item in key]
    return key
