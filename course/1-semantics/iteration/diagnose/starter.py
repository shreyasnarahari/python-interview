"""Three symptoms in a function that reads a log file in portions.

1. "We collect the portions and write them at the end. They are all the same, or empty."
2. "After a day, the service cannot open files any more. We only ever read the first portion."
3. "With size=0 it reads the whole file into memory."

read_batches(path, size) should:

- yield lists of up to size lines, without the line breaks. The last list may be shorter;
- hold one list at a time, and read no more of the file than that needs;
- leave the lists that it has yielded alone;
- open the file when the first list is asked for, and close it at the end, after an error, and
  when the caller closes the generator;
- raise ValueError for a size below 1, at the latest when the first list is asked for.

first_batch(path, size) should return the first list, or an empty one for an empty file. The file
is closed when it returns.

Do not rely on Python closing the file at some time. Write a small script that keeps a list of
the open files, and find out which ones are open after each call.
"""

from collections.abc import Iterator
from pathlib import Path


def read_batches(path: Path, size: int) -> Iterator[list[str]]:
    stream = path.open(encoding="utf-8")
    batch: list[str] = []
    for line in stream:
        batch.append(line.rstrip("\n"))
        if len(batch) == size:
            yield batch
            batch.clear()
    if batch:
        yield batch


def first_batch(path: Path, size: int) -> list[str]:
    for batch in read_batches(path, size):
        return batch
    return []
