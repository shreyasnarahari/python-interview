"""Mask with one large number instead of many small ones.

Python calculates with integers of any size, and it does so in C. The two conversions copy the data,
and so does the operation, but all three run at the speed of the memory.
"""


def mask(data: bytes, key: bytes) -> bytes:
    if len(key) != 4:
        raise ValueError("the key must have 4 bytes")
    size = len(data)
    repeated = (key * (size // 4 + 1))[:size]
    number = int.from_bytes(data, "little") ^ int.from_bytes(repeated, "little")
    return number.to_bytes((number.bit_length() + 7) // 8, "little")
