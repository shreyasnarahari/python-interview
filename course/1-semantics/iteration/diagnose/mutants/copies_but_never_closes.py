# rejected by: test_the_file_is_closed_at_the_end
from collections.abc import Generator
from contextlib import closing
from itertools import islice
from pathlib import Path


def read_batches(path: Path, size: int) -> Generator[list[str]]:
    if size < 1:
        raise ValueError("size must be positive")
    lines = (line.rstrip("\n") for line in path.open(encoding="utf-8"))
    while batch := list(islice(lines, size)):
        yield batch


def first_batch(path: Path, size: int) -> list[str]:
    with closing(read_batches(path, size)) as batches:
        return next(batches, [])
