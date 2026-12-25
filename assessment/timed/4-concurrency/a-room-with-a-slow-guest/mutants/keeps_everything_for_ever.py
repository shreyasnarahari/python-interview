# rejected by: test_a_guest_who_is_too_far_behind
import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

Send = Callable[[str], Awaitable[None]]


@dataclass(eq=False)
class _Guest:
    queue: asyncio.Queue[str]
    task: asyncio.Task[None]


class Room:
    def __init__(self, limit: int = 100) -> None:
        self.limit = limit
        self._guests: dict[str, _Guest] = {}
        self._ending: set[asyncio.Task[None]] = set()

    @property
    def guests(self) -> set[str]:
        return set(self._guests)

    def join(self, name: str, send: Send) -> None:
        self._remove(name)
        queue: asyncio.Queue[str] = asyncio.Queue()
        task = asyncio.create_task(self._serve(name, queue, send))
        self._guests[name] = _Guest(queue, task)

    async def _serve(self, name: str, queue: asyncio.Queue[str], send: Send) -> None:
        try:
            while True:
                await send(await queue.get())
        except ConnectionError:
            guest = self._guests.get(name)
            if guest is not None and guest.queue is queue:
                del self._guests[name]

    def _remove(self, name: str) -> None:
        guest = self._guests.pop(name, None)
        if guest is not None:
            guest.task.cancel()
            self._ending.add(guest.task)
            guest.task.add_done_callback(self._ending.discard)

    def say(self, text: str) -> None:
        for name, guest in list(self._guests.items()):
            try:
                guest.queue.put_nowait(text)
            except asyncio.QueueFull:
                self._remove(name)

    async def close(self) -> None:
        for name in self.guests:
            self._remove(name)
        await asyncio.gather(*self._ending, return_exceptions=True)
