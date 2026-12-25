# rejected by: test_forwards_and_counts
from typing import Any


class Proxy:
    def __init__(self, target: object) -> None:
        self.target = target
        self.reads = 0

    def __getattr__(self, name: str) -> Any:
        is_special = name.startswith("__") or name.endswith("__")
        if is_special or name in ("target", "reads"):
            raise AttributeError(f"{type(self).__name__!r} object has no attribute {name!r}")
        value = getattr(self.target, name)
        self.reads += 1
        return value
