"""Reference for iteration/diagnose.

1. The function yielded one list again and again, and cleared it after each time. Whoever kept it
   had a reference to that one list. A new list for each portion belongs to the caller.
2. Nobody closed the file. "with" in the generator closes it at the end and after an error. But
   first_batch() leaves the loop early, and then the generator is only paused, inside of "with".
   The caller has to close it, for example with contextlib.closing().
3. len(batch) == 0 is never true after an append, so the list grew until the end of the file.

There are two owners: the generator owns the file, and the caller owns the generator.
"""

from collections.abc import Generator
from contextlib import closing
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
    with closing(read_batches(path, size)) as batches:
        return next(batches, [])
