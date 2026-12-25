# rejected by: test_unused_sessions_are_freed_at_once
from collections.abc import Callable
from typing import ClassVar
from weakref import WeakSet


class Session:
    _open: ClassVar["WeakSet[Session]"] = WeakSet()

    def __init__(self, user: str, pages: list[str]) -> None:
        self.user = user
        self.pages = pages
        self.closed = False
        self._callbacks: list[Callable[[], None]] = [self._log]
        self._summaries: dict[str, str] = {}
        Session._open.add(self)

    def _log(self) -> None:
        pass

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
