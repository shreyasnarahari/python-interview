# rejected by: test_shallow_copy
# rejected by: test_deep_copy_and_pickle
from typing import Any


class Proxy:
    def __init__(self, target: object) -> None:
        self.target = target
        self.reads = 0

    def __getattr__(self, name: str) -> Any:
        is_special = name.startswith("__") and name.endswith("__")
        if is_special or name in ("target", "reads"):
            raise AttributeError(f"{type(self).__name__!r} object has no attribute {name!r}")
        value = getattr(self.target, name)
        self.reads += 1
        return value

    def __getstate__(self) -> dict[str, object]:
        return {"target": self.target, "reads": 0}
