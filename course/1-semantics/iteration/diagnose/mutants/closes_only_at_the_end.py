# rejected by: test_the_file_is_closed_with_the_generator
# rejected by: test_the_file_is_closed_after_an_error
from collections.abc import Generator
from contextlib import closing
from itertools import islice
from pathlib import Path


def read_batches(path: Path, size: int) -> Generator[list[str]]:
    if size < 1:
        raise ValueError("size must be positive")
    stream = path.open(encoding="utf-8")
    lines = (line.rstrip("\n") for line in stream)
    while batch := list(islice(lines, size)):
        yield batch
    stream.close()


def first_batch(path: Path, size: int) -> list[str]:
    with closing(read_batches(path, size)) as batches:
        return next(batches, [])
