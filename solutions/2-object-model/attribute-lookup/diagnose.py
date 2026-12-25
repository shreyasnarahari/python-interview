"""Reference for attribute-lookup/diagnose.

Cause: copy and pickle create the new object with cls.__new__(cls), without calling __init__, and
then look for __setstate__ on it. The new object has no attributes yet. So __getattr__ runs, reads
self.target, does not find it, and calls __getattr__ again for "target", and so on.

Repair: __getattr__ runs only for names that are missing. If the missing name is one of our own,
the object is not ready, and forwarding makes no sense. Refusing all special names fixes the
second problem: a target with its own __deepcopy__ or __reduce_ex__ would otherwise be asked how
to copy the proxy.
"""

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
