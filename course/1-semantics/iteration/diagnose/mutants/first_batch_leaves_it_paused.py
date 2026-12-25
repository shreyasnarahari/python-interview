# rejected by: test_first_batch
from collections.abc import Generator
from itertools import islice
from pathlib import Path


def read_batches(path: Path, size: int) -> Generator[list[str]]:
    if size < 1:
        raise ValueError("size must be positive")
    with path.open(encoding="utf-8") as stream:
        lines = (line.rstrip("\n") for line in stream)
        while batch := list(islice(lines, size)):
            yield batch


def first_batch(path: Path, size: int) -> list[str]:
    return next(read_batches(path, size), [])
