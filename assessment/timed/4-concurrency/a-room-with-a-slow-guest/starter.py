"""Time: 25 minutes.

Symptom: in the chat, one guest with a bad connection freezes the room for everybody. If a guest is
gone, the next message ends with ConnectionError, and those who come later in the list never get it.

A Room sends each message to all guests. It should:

- return from say() at once: say() is an ordinary function that puts the text into the queue of each
  guest;
- send the messages to each guest in the order of say(), one after the other, and to all guests at
  the same time;
- keep at most "limit" messages that wait for one guest. A guest who is further behind than that is
  removed;
- remove a guest whose send() raises ConnectionError. The others notice nothing;
- tell with room.guests, a set, who is there. A name that joins again replaces the old connection;
- stop everything in close(): when it returns, no send() is running any more, and guests is empty.

join() and say() are called while an event loop runs.
"""

import asyncio
from collections.abc import Awaitable, Callable

Send = Callable[[str], Awaitable[None]]


class Room:
    def __init__(self, limit: int = 100) -> None:
        self.limit = limit
        self._guests: dict[str, Send] = {}

    @property
    def guests(self) -> set[str]:
        return set(self._guests)

    def join(self, name: str, send: Send) -> None:
        self._guests[name] = send

    def say(self, text: str) -> None:
        asyncio.create_task(self._send_to_all(text))

    async def _send_to_all(self, text: str) -> None:
        for send in self._guests.values():
            await send(text)

    async def close(self) -> None:
        self._guests.clear()
