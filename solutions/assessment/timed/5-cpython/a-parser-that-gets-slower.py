"""Reference for a-parser-that-gets-slower.

"rest = rest[2 + size :]" copies everything that is left, once for each field. With n fields, that
is about n times half of the data. The profiler blames fields(), because slicing is not a call of
its own.

A position that moves copies nothing. A memoryview would allow slices without copies, too, but here
an integer is enough. The view is only used to accept all three types and to give the buffer back at
the end.

rest[1] also raised IndexError for a single byte at the end.
"""

from collections.abc import Iterator


def fields(data: bytes | bytearray | memoryview) -> Iterator[bytes]:
    with memoryview(data) as view:
        position = 0
        while position < len(view):
            start = position + 2
            end = start + int.from_bytes(view[position:start], "big")
            if start > len(view) or end > len(view):
                raise ValueError("the data ends in the middle of a field")
            yield bytes(view[start:end])
            position = end
