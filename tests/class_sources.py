"""Run class definitions from text, so that one test can cover several ways to annotate."""

from __future__ import annotations

import sys
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from types import ModuleType

FUTURE = "from __future__ import annotations\n"


@contextmanager
def module_from(source: str, **names: object) -> Iterator[ModuleType]:
    """A real module with the given names and the result of running the source."""
    module = ModuleType(f"source_{uuid.uuid4().hex}")
    vars(module).update(names)
    sys.modules[module.__name__] = module
    try:
        exec(compile(source, module.__name__, "exec", dont_inherit=True), vars(module))
        yield module
    finally:
        del sys.modules[module.__name__]
