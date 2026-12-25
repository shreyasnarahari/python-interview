"""Symptom: copying a Proxy ends in "RecursionError: maximum recursion depth exceeded".

A Proxy stands in front of any object and forwards what it does not have itself. It should:

- forward ordinary attributes to its target, and count how many it has forwarded in "reads";
- raise AttributeError for a name that the target does not have, so that hasattr() works;
- not forward special names, the ones that begin and end with two underscores. Python and its
  libraries look for them to find out what the proxy itself can do. A proxy that answers for its
  target is copied and pickled as something it is not;
- work with copy.copy (same target), copy.deepcopy (copied target) and pickle (copied target).
  Each gives a new Proxy with the same number of reads;
- raise AttributeError, and not recurse, when it is used before __init__ has run.

Find out what copy.copy() does before it calls any of your code. Print the name in __getattr__,
and set sys.setrecursionlimit(60) to keep the output short.
"""

from typing import Any


class Proxy:
    def __init__(self, target: object) -> None:
        self.target = target
        self.reads = 0

    def __getattr__(self, name: str) -> Any:
        self.reads += 1
        return getattr(self.target, name)
