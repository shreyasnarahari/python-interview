from pathlib import Path

import pytest

from tests.helpers import load_module

solution = load_module(Path(__file__).with_name("solution.py"))


def test_shared_views() -> None:
    packet = bytearray(b"abcdef")
    header, payload = solution.split_packet(packet, 2)
    packet[0] = ord("z")
    assert header.tobytes() == b"zb"
    assert payload.tobytes() == b"cdef"
    assert header.obj is packet
    with pytest.raises(ValueError):
        solution.split_packet(packet, 99)
