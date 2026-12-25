import tracemalloc
from types import ModuleType

import pytest


def packed(*fields: bytes) -> bytes:
    return b"".join(len(field).to_bytes(2, "big") + field for field in fields)


@pytest.mark.keeps
def test_fields(subject: ModuleType) -> None:
    expected = [b"one", b"", bytes(700), b"\0"]
    data = packed(*expected)
    for kind in (bytes, bytearray, memoryview):
        found = list(subject.fields(kind(data)))
        assert found == expected and {type(field) for field in found} == {bytes}
    assert list(subject.fields(b"")) == []


@pytest.mark.keeps
@pytest.mark.parametrize("missing", [1, 3])
def test_a_field_that_is_cut_off(subject: ModuleType, missing: int) -> None:
    stream = subject.fields(packed(b"good", b"abc")[:-missing])
    assert next(stream) == b"good"
    with pytest.raises(ValueError):
        next(stream)


def test_a_length_that_is_cut_off(subject: ModuleType) -> None:
    stream = subject.fields(packed(b"good") + b"\0")
    assert next(stream) == b"good"
    with pytest.raises(ValueError):
        next(stream)


def test_nothing_is_copied_twice(subject: ModuleType) -> None:
    """Count the memory instead of the time: a copy of the rest shows at once."""
    data = packed(*[bytes(1_000)] * 4_000)
    stream = subject.fields(data)
    next(stream)
    tracemalloc.start()
    try:
        assert len(next(stream)) == 1_000
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert peak < 100_000, f"{peak} bytes for a field of 1,000"


def test_the_first_field_needs_no_copy_of_all(subject: ModuleType) -> None:
    data = bytearray(packed(*[bytes(1_000)] * 4_000))
    tracemalloc.start()
    try:
        stream = subject.fields(data)
        next(stream)
        peak = tracemalloc.get_traced_memory()[1]
        stream.close()
    finally:
        tracemalloc.stop()
    assert peak < 100_000
    data.append(1)  # nobody holds the buffer any more
