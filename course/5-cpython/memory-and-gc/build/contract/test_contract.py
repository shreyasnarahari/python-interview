import struct
import tracemalloc
from types import ModuleType
from typing import Any

import pytest


def message(kind: int, payload: bytes) -> bytes:
    return struct.pack(">BI", kind, len(payload)) + payload


def read(receiver: Any) -> list[tuple[int, bytes]]:
    return [(kind, bytes(payload)) for kind, payload in receiver.messages()]


def test_messages_arrive_in_pieces(subject: ModuleType) -> None:
    expected = [(1, b"one"), (2, b""), (255, bytes(300)), (0, b"last")]
    stream = b"".join(message(*item) for item in expected)
    for size in (1, 4, 5, 7, len(stream)):
        receiver = subject.Receiver()
        found = []
        for start in range(0, len(stream), size):
            receiver.feed(stream[start : start + size])
            found += read(receiver)
        assert found == expected, f"in pieces of {size} bytes"
        assert read(receiver) == []


def test_payload_is_a_view_of_the_buffer(subject: ModuleType) -> None:
    receiver = subject.Receiver()
    receiver.feed(message(1, b"first") + message(2, b"second"))
    owners = []
    for _, payload in receiver.messages():
        assert isinstance(payload, memoryview)
        assert payload.readonly
        owners.append(payload.obj)
    assert len(owners) == 2
    assert owners[0] is owners[1], "both messages are in the same buffer"


def test_nothing_is_copied(subject: ModuleType) -> None:
    size = 4_000_000
    receiver = subject.Receiver()
    receiver.feed(message(7, bytes(size)))
    tracemalloc.start()
    try:
        lengths = [len(payload) for _, payload in receiver.messages()]
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert lengths == [size]
    assert peak < size / 10


def test_a_payload_ends_with_its_round(subject: ModuleType) -> None:
    receiver = subject.Receiver()
    receiver.feed(message(1, b"first") + message(2, b"second"))
    kept: list[memoryview] = []
    for _, payload in receiver.messages():
        for earlier in kept:
            with pytest.raises(ValueError, match="released"):
                len(earlier)
        kept.append(payload)
    assert len(kept) == 2
    with pytest.raises(ValueError, match="released"):
        len(kept[1])
    receiver.feed(message(3, b"third"))  # nothing holds the buffer
    assert read(receiver) == [(3, b"third")]


class Stop(Exception):
    pass


@pytest.mark.parametrize("how", ["break", "error"])
def test_a_loop_that_ends_early(subject: ModuleType, how: str) -> None:
    receiver = subject.Receiver()
    receiver.feed(message(1, b"first") + message(2, b"second"))
    kept = []
    try:
        for _, payload in receiver.messages():
            kept.append(payload)
            if how == "error":
                raise Stop
            break
    except Stop:
        pass
    with pytest.raises(ValueError, match="released"):
        len(kept[0])
    receiver.feed(message(3, b"third"))
    assert read(receiver) == [(2, b"second"), (3, b"third")]


def test_handled_messages_leave_the_memory(subject: ModuleType) -> None:
    receiver = subject.Receiver()
    data = message(1, bytes(10_000)) + message(2, b"end")[:-1]
    tracemalloc.start()
    try:
        for _ in range(200):
            receiver.feed(data)
            receiver.feed(b"!")
            assert [kind for kind, _ in receiver.messages()] == [1, 2]
        used = tracemalloc.get_traced_memory()[0]
    finally:
        tracemalloc.stop()
    assert used < 10 * len(data)


def test_a_view_that_somebody_keeps(subject: ModuleType) -> None:
    receiver = subject.Receiver()
    receiver.feed(message(1, b"first") + message(2, b"second") + message(3, b"third")[:6])
    own = None
    for _, payload in receiver.messages():
        own = payload[1:3]
        break
    assert own is not None and bytes(own) == b"ir"
    rest = message(3, b"third")[6:]
    for _ in range(2):
        with pytest.raises(BufferError):
            receiver.feed(rest)
    assert bytes(own) == b"ir"
    own.release()
    receiver.feed(rest)
    assert read(receiver) == [(2, b"second"), (3, b"third")]


def test_a_length_above_the_limit(subject: ModuleType) -> None:
    receiver = subject.Receiver(limit=10)
    receiver.feed(message(1, bytes(10)) + struct.pack(">BI", 2, 11))
    found = []
    with pytest.raises(ValueError, match="11"):
        for kind, payload in receiver.messages():
            found.append((kind, len(payload)))
    assert found == [(1, 10)]
