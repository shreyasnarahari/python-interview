"""Two symptoms in a service that keeps a session for each user:

1. Memory grows with every user, although hardly anybody stays for long.
2. After one damaged record, the session is dead: every receive() raises "BufferError: Existing
   exports of data: object cannot be re-sized".

A record is a sign (+ or -), one byte for the number of digits, and the digits. The service should:

- return the same Session for a user as long as somebody uses it. When nobody does, the session is
  freed at once. It must not wait for the garbage collector, whether or not it ever had a damaged
  record. len(sessions) is the number of sessions that are in use;
- add up the records in Session.total. Data arrives in pieces, and an incomplete record waits;
- skip a damaged record, and go on with the next one. Each record is handled once;
- keep the last error in Session.last_error, with its type and message, for the support team. It is
  None if nothing has been wrong.

Several things keep something alive here that should be gone. Draw who refers to whom before you
change anything. weakref.ref shows whether a session is gone, and gc.get_referrers who holds it.
"""

from collections.abc import Callable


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
        view = memoryview(self._buffer)
        position = 0
        while position + 2 <= len(view) and position + 2 + view[position + 1] <= len(view):
            end = position + 2 + view[position + 1]
            self._handle(view[position:end])
            position = end
        view.release()
        del self._buffer[:position]

    def _handle(self, record: memoryview) -> None:
        try:
            action = self._actions[chr(record[0])]
            action(int(bytes(record[2:])))
        except (KeyError, ValueError) as error:
            self.last_error = error


class Sessions:
    def __init__(self) -> None:
        self._by_user: dict[str, Session] = {}

    def __len__(self) -> int:
        return len(self._by_user)

    def get(self, user: str) -> Session:
        session = self._by_user.get(user)
        if session is None:
            session = self._by_user[user] = Session(user)
        return session
