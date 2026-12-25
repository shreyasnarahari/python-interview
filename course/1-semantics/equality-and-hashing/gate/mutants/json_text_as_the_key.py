# rejected by: test_the_same_document
import json
from collections.abc import Hashable
from typing import Any


def freeze(document: Any) -> Hashable:
    return json.dumps(document, sort_keys=True, allow_nan=False)


def thaw(key: Hashable) -> Any:
    assert isinstance(key, str)
    return json.loads(key)
