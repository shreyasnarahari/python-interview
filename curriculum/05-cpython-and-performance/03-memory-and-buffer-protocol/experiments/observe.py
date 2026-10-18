def main() -> None:
    packet = bytearray(b"abc")
    view = memoryview(packet)
    part = view[:2]
    packet[0] = ord("z")
    assert part.tobytes() == b"zb"
    assert part.obj is packet
    assert part.tobytes() is not part.obj
