# rejected by: test_goes_on_after_a_damaged_record
from collections.abc import Callable
from typing import ClassVar
from weakref import WeakValueDictionary


class Session:
    def __init__(self, user: str) -> None:
        self.user = user
        self.total = 0
        self.last_error: Exception | None = None
        self._buffer = bytearray()

    def _add(self, amount: int) -> None:
        self.total += amount

    def _subtract(self, amount: int) -> None:
        self.total -= amount

    _actions: ClassVar[dict[str, Callable[["Session", int], None]]] = {
        "+": _add,
        "-": _subtract,
    }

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
            action(self, int(bytes(record[2:])))
        except (KeyError, ValueError) as error:
            self._buffer = bytearray()
            self.last_error = error.with_traceback(None)


class Sessions:
    def __init__(self) -> None:
        self._by_user: WeakValueDictionary[str, Session] = WeakValueDictionary()

    def __len__(self) -> int:
        return len(self._by_user)

    def get(self, user: str) -> Session:
        session = self._by_user.get(user)
        if session is None:
            session = self._by_user[user] = Session(user)
        return session
