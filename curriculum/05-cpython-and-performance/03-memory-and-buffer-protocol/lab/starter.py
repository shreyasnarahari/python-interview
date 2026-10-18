def split_packet(data: bytes | bytearray, header_size: int = 64) -> tuple[memoryview, memoryview]:
    """Return header and payload views without copying payload bytes; validate bounds."""
    raise NotImplementedError
