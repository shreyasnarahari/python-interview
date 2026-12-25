# rejected by: test_the_target_does_not_answer_for_the_proxy
from typing import Any


class Proxy:
    def __init__(self, target: object) -> None:
        self.target = target
        self.reads = 0

    def __getattr__(self, name: str) -> Any:
        if name in ("target", "reads", "__setstate__"):
            raise AttributeError(f"{type(self).__name__!r} object has no attribute {name!r}")
        value = getattr(self.target, name)
        self.reads += 1
        return value
