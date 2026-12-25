import asyncio
from types import ModuleType

import pytest

from tests.concurrency import within


async def turns(count: int = 20) -> None:
    for _ in range(count):
        await asyncio.sleep(0)


class Guest:
    def __init__(self, *, slow: bool = False, breaks_at: str | None = None) -> None:
        self.gate, self.breaks_at = asyncio.Event(), breaks_at
        self.got: list[str] = []
        self.running = 0
        if not slow:
            self.gate.set()

    async def send(self, text: str) -> None:
        assert self.running == 0, "two messages to one guest at the same time"
        self.running += 1
        try:
            await self.gate.wait()
            await asyncio.sleep(0)
            if text == self.breaks_at:
                raise ConnectionError
            self.got.append(text)
        finally:
            await turns(5)  # closing a connection takes a moment
            self.running -= 1


async def test_a_slow_guest_holds_back_nobody(subject: ModuleType) -> None:
    room, slow, quick = subject.Room(), Guest(slow=True), Guest()
    room.join("slow", slow.send)
    room.join("quick", quick.send)
    for text in "abc":
        room.say(text)
    await turns(40)
    assert quick.got == ["a", "b", "c"] and slow.got == []
    slow.gate.set()
    await turns(40)
    assert slow.got == ["a", "b", "c"]
    assert room.guests == {"slow", "quick"}
    await within(1, room.close())


async def test_a_guest_who_is_gone(subject: ModuleType) -> None:
    room, gone, other = subject.Room(), Guest(breaks_at="b"), Guest()
    room.join("gone", gone.send)
    room.join("other", other.send)
    for text in "abc":
        room.say(text)
    await turns(60)
    assert (gone.got, other.got) == (["a"], ["a", "b", "c"])
    assert room.guests == {"other"}
    await within(1, room.close())


async def test_a_guest_who_is_too_far_behind(subject: ModuleType) -> None:
    room, slow, quick = subject.Room(limit=3), Guest(slow=True), Guest()
    room.join("slow", slow.send)
    room.join("quick", quick.send)
    for number in range(10):
        room.say(str(number))
        await turns(10)
        # One message is on its way, and three wait.
        assert ("slow" in room.guests) is (number < 4), number
    assert len(quick.got) == 10
    await turns()
    assert slow.running == 0, "a removed guest still gets something"
    await within(1, room.close())


@pytest.mark.keeps
async def test_joining_again(subject: ModuleType) -> None:
    room, old, new = subject.Room(), Guest(slow=True, breaks_at="a"), Guest()
    room.join("ada", old.send)
    room.say("a")
    await turns()
    room.join("ada", new.send)
    room.say("b")
    old.gate.set()
    await turns(40)
    assert (old.got, new.got, room.guests) == ([], ["b"], {"ada"})
    await within(1, room.close())


@pytest.mark.keeps
async def test_an_old_connection_that_breaks_late(subject: ModuleType) -> None:
    """Closing a connection can fail as well. That must not remove the new one."""

    async def breaks_when_cancelled(text: str) -> None:
        try:
            await asyncio.sleep(60)
        except asyncio.CancelledError:
            raise ConnectionError from None

    room, new = subject.Room(), Guest()
    room.join("ada", breaks_when_cancelled)
    room.say("a")
    await turns()
    room.join("ada", new.send)
    await turns()
    room.say("b")
    await turns()
    assert (new.got, room.guests) == (["b"], {"ada"})
    await within(1, room.close())


async def test_close_waits(subject: ModuleType) -> None:
    before = asyncio.all_tasks()
    room, guests = subject.Room(limit=2), [Guest(slow=True) for _ in range(3)]
    for number, guest in enumerate(guests):
        room.join(str(number), guest.send)
    room.say("a")
    await turns()
    assert [guest.running for guest in guests] == [1, 1, 1]
    room.join("0", Guest().send)
    await within(1, room.close())
    assert [guest.running for guest in guests] == [0, 0, 0]
    assert room.guests == set()
    assert asyncio.all_tasks() == before


@pytest.mark.keeps
async def test_an_empty_room(subject: ModuleType) -> None:
    room = subject.Room()
    room.say("a")
    await turns()
    await within(1, room.close())
    assert room.guests == set()
