"""Reference for memory-and-gc/diagnose.

Four references that should not be there:

1. Sessions keeps every session in a dictionary for ever. A WeakValueDictionary finds a session
   while somebody else holds it, and does not hold it itself.
2. self._actions contains bound methods, and a bound method refers to its object. So each session is
   part of a cycle, and only the collector could free it. The table belongs to the class, with plain
   functions in it.
3. last_error refers to its traceback, that to the frame of _handle(), and the frame to "record",
   which is a view of the buffer. While it exists, the buffer cannot change its size. "with"
   releases the views when the block ends, whoever still refers to them.
4. The same frame has the variable "self". So an error closes another cycle: session, last_error,
   traceback, frame, session. Without its traceback, the error still has its type and its message.
   The KeyError of an unknown sign has no context here. If an error had one, that would need the
   same treatment.

Releasing the view without the last step would hide symptom 2 and leave symptom 1 for some users.
"""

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
