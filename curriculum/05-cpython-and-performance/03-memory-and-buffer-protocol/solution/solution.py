def split_packet(data: bytes | bytearray, header_size: int = 64) -> tuple[memoryview, memoryview]:
    if not 0 <= header_size <= len(data):
        raise ValueError("header_size must fit within data")
    view = memoryview(data)
    return view[:header_size], view[header_size:]
