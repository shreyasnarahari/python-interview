import ctypes


def main() -> None:
    strlen = ctypes.CDLL(None).strlen
    strlen.argtypes = [ctypes.c_char_p]
    strlen.restype = ctypes.c_size_t
    value = b"python\0ignored"
    assert len(value) == 14
    assert strlen(value) == 6


if __name__ == "__main__":
    main()
