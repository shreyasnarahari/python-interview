# rejected by: test_unused_sessions_are_freed_at_once
import gc
from collections.abc import Callable
from weakref import WeakValueDictionary


class Session:
    def __init__(self, user: str) -> None:
        self.user = user
        self.total = 0
        self.last_error: Exception | None = None
        self._buffer = bytearray()
        self._actions: dict[str, Callable[[int], None]] = {"+": self._add, "-": self._subtract}

    def _add(self, amount: int) -> None:
        self.total += amount

    def _subtract(self, amount: int) -> None:
        self.total -= amount

    def receive(self, data: bytes) -> None:
        self._buffer += data
        position = 0
        with memoryview(self._buffer) as view:
            while position + 2 <= len(view) and position + 2 + view[position + 1] <= len(view):
                end = position + 2 + view[position + 1]
                with view[position:end] as record:
                    self._handle(record)
                position = end
        del self._buffer[:position]

    def _handle(self, record: memoryview) -> None:
        try:
            action = self._actions[chr(record[0])]
            action(int(bytes(record[2:])))
        except (KeyError, ValueError) as error:
            self.last_error = error.with_traceback(None)


class Sessions:
    def __init__(self) -> None:
        self._by_user: WeakValueDictionary[str, Session] = WeakValueDictionary()

    def __len__(self) -> int:
        return len(self._by_user)

    def get(self, user: str) -> Session:
        gc.collect()
        session = self._by_user.get(user)
        if session is None:
            session = self._by_user[user] = Session(user)
        return session
