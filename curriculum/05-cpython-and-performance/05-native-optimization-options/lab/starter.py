import ctypes


def c_string_length(value: bytes) -> int:
    """Call the platform C library's strlen with explicit ctypes types."""
    _libc = ctypes.CDLL(None)
    raise NotImplementedError
