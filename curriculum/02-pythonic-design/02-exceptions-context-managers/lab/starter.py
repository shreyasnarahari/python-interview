from collections.abc import Iterator
from pathlib import Path
from typing import IO


def atomic_writer(path: Path) -> Iterator[IO[str]]:
    """Provide a context manager that atomically replaces path after a successful write."""
    raise NotImplementedError
