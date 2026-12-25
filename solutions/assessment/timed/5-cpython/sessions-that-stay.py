"""Reference for sessions-that-stay.

Three things held the sessions:

1. @cache on a method stores its results in one dictionary for the whole class, and "self" is part
   of the key. So the cache refers to every session that has ever been asked for a summary. A
   dictionary in the session dies together with it.
2. The list of open sessions was never cleaned up. A WeakSet counts without holding.
3. The bound method in _callbacks refers to the session, which refers to the list: a cycle. It would
   only have been freed by the collector.

gc.collect() could not help with the first two, because these sessions were reachable.
"""

from collections.abc import Callable
from typing import ClassVar
from weakref import WeakSet


class Session:
    _open: ClassVar["WeakSet[Session]"] = WeakSet()

    def __init__(self, user: str, pages: list[str]) -> None:
        self.user = user
        self.pages = pages
        self.closed = False
        self._callbacks: list[Callable[[], None]] = []
        self._summaries: dict[str, str] = {}
        Session._open.add(self)

    def summary(self, language: str) -> str:
        if language not in self._summaries:
            self._summaries[language] = f"{self.user} [{language}]: {len(self.pages)} pages"
        return self._summaries[language]

    def on_close(self, function: Callable[[], None]) -> None:
        self._callbacks.append(function)

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True
        Session._open.discard(self)
        callbacks, self._callbacks = self._callbacks, []
        for function in callbacks:
            function()

    @classmethod
    def open_sessions(cls) -> int:
        return len(cls._open)
