# rejected by: test_a_field_that_is_cut_off
from collections.abc import Iterator


def fields(data: bytes | bytearray | memoryview) -> Iterator[bytes]:
    with memoryview(data) as view:
        position = 0
        while position < len(view):
            start = position + 2
            end = start + int.from_bytes(view[position:start], "big")
            yield bytes(view[start:end])
            position = end
