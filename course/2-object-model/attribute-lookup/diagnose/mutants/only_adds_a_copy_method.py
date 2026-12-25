# rejected by: test_deep_copy_and_pickle
from typing import Any


class Proxy:
    def __init__(self, target: object) -> None:
        self.target = target
        self.reads = 0

    def __copy__(self) -> "Proxy":
        result = Proxy(self.target)
        result.reads = self.reads
        return result

    def __getattr__(self, name: str) -> Any:
        value = getattr(self.target, name)
        self.reads += 1
        return value
