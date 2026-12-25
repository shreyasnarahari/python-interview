"""Call the C function mask_bytes() in a shared library, without the Python API."""

import ctypes
from collections.abc import Callable


def load(library: str) -> Callable[[bytes, bytes], bytes]:
    function = ctypes.CDLL(library).mask_bytes
    # The two pointers to bytes are not strings that end with a zero, so the length goes along.
    function.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_char_p]
    function.restype = None

    def mask(data: bytes, key: bytes) -> bytes:
        if len(key) != 4:
            raise ValueError("the key must have 4 bytes")
        result = ctypes.create_string_buffer(len(data) + 1)
        function(data, len(data), key, result)
        return result.raw[: len(data)]

    return mask
