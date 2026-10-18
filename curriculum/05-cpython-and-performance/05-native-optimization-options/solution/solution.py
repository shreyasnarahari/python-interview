import ctypes

_strlen = ctypes.CDLL(None).strlen
_strlen.argtypes = [ctypes.c_char_p]
_strlen.restype = ctypes.c_size_t


def c_string_length(value: bytes) -> int:
    """Return the length visible to C's NUL-terminated strlen function."""
    return int(_strlen(value))
