"""Time: 25 minutes.

Symptom: the server needs more memory every hour, although old sessions are thrown away.
gc.collect() does not help. tracemalloc points to the line that creates the list of pages.

What must hold for a Session:

- summary(language) is computed once for each session and language, and then remembered;
- once nobody uses a session any more, it is freed at once, with its pages. That must not wait for
  the garbage collector, and it holds whatever was called before;
- on_close(function) registers a function without arguments. close() calls all of them once, in the
  order in which they were registered. A second close() does nothing;
- Session.open_sessions() returns the number of sessions that exist and are not closed.
"""

from collections.abc import Callable
from functools import cache
from typing import ClassVar


class Session:
    _open: ClassVar[list["Session"]] = []

    def __init__(self, user: str, pages: list[str]) -> None:
        self.user = user
        self.pages = pages
        self._callbacks: list[Callable[[], None]] = [self._say_goodbye]
        Session._open.append(self)

    def _say_goodbye(self) -> None:
        self.closed = True

    @cache  # noqa: B019
    def summary(self, language: str) -> str:
        return f"{self.user} [{language}]: {len(self.pages)} pages"

    def on_close(self, function: Callable[[], None]) -> None:
        self._callbacks.append(function)

    def close(self) -> None:
        for function in self._callbacks:
            function()

    @classmethod
    def open_sessions(cls) -> int:
        return len(cls._open)
