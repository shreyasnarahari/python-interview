"""Time: 20 minutes.

Symptom: twice as much data takes four times as long. For a file of 100 MB, nobody has ever seen the
end. Python's profiler says that nearly all of the time is spent in fields() itself.

fields(data) reads a sequence of fields. Each begins with two bytes for its length, the high one
first, and then has so many bytes. It should:

- yield each field as bytes, in order, and take time that grows only as fast as the data;
- need little more memory than the data and the field that it returns;
- accept bytes, bytearray and memoryview;
- raise ValueError if the data ends in the middle of a field. The fields before it come first;
- leave a bytearray free to grow once the generator has ended or was closed.
"""

from collections.abc import Iterator


def fields(data: bytes | bytearray | memoryview) -> Iterator[bytes]:
    rest = bytes(data)
    while rest:
        size = rest[0] * 256 + rest[1]
        field = rest[2 : 2 + size]
        if len(field) < size:
            raise ValueError("the data ends in the middle of a field")
        yield field
        rest = rest[2 + size :]
