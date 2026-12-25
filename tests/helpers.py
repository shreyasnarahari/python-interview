"""Load same-named lab and solution modules without import collisions."""

from __future__ import annotations

import hashlib
import importlib
import importlib.util
import shutil
import sys
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType


def load_module(path: Path) -> ModuleType:
    digest = hashlib.sha256(str(path.resolve()).encode()).hexdigest()[:16]
    name = f"course_{path.stem}_{digest}"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@contextmanager
def importable(subject: ModuleType) -> Iterator[ModuleType]:
    """The submission under a real module name, so that child processes can import it."""
    name = f"submission_{uuid.uuid4().hex}"
    with TemporaryDirectory() as folder:
        shutil.copyfile(str(subject.__file__), Path(folder) / f"{name}.py")
        sys.path.insert(0, folder)
        try:
            yield importlib.import_module(name)
        finally:
            sys.path.remove(folder)
            sys.modules.pop(name, None)
