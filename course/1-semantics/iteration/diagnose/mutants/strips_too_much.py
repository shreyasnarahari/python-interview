# rejected by: test_batches_can_be_kept
from collections.abc import Generator
from contextlib import closing
from itertools import islice
from pathlib import Path


def read_batches(path: Path, size: int) -> Generator[list[str]]:
    if size < 1:
        raise ValueError("size must be positive")
    with path.open(encoding="utf-8") as stream:
        lines = (line.strip() for line in stream if line.strip())
        while batch := list(islice(lines, size)):
            yield batch


def first_batch(path: Path, size: int) -> list[str]:
    with closing(read_batches(path, size)) as batches:
        return next(batches, [])
