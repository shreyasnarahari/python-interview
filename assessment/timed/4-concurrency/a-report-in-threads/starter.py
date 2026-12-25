"""Time: 20 minutes.

Symptom: the totals of the daily report are too low on some days. No error is shown. On those days,
one of the files was damaged. On a server with a free-threaded Python, they are too low nearly every
day.

totals(names, read, workers) reads files at the same time and adds up their numbers by key. It
should:

- return the sum for each key, over all files, whatever the threads do at the same time;
- if reading fails for some files, wait for all others, and then raise an ExceptionGroup with all
  the errors. Each has a note (add_note) that contains the name of its file. A total that is not
  complete must never look like one that is;
- call read() exactly once for each file, in at most "workers" threads, and leave no thread behind.
"""

from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor


def totals(
    names: Sequence[str], read: Callable[[str], dict[str, int]], workers: int = 4
) -> dict[str, int]:
    result: dict[str, int] = {}

    def add(name: str) -> None:
        for key, number in read(name).items():
            result[key] = result.get(key, 0) + number

    pool = ThreadPoolExecutor(workers)
    for name in names:
        pool.submit(add, name)
    pool.shutdown()
    return result
