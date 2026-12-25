"""A part of a chat server. Every payload arrives masked, as WebSocket clients must send it.

Do not change this file. serve() is the program whose speed matters.
"""

import json
import random
from collections.abc import Callable

Mask = Callable[[bytes, bytes], bytes]


def mask_slowly(data: bytes, key: bytes) -> bytes:
    """What the server uses today: byte n is combined with byte n % 4 of the key."""
    if len(key) != 4:
        raise ValueError("the key must have 4 bytes")
    return bytes(byte ^ key[position % 4] for position, byte in enumerate(data))


def messages(count: int = 400) -> list[tuple[bytes, bytes]]:
    """Mostly short lines of text, sometimes a page, and now and then a picture."""
    chance = random.Random(4)
    found = []
    for number in range(count):
        size = chance.randint(20, 200)
        if number % 10 == 3:
            size = 20_000 if number % 100 == 3 else 2_000
        text = "".join(chance.choices("abcdefgh ", k=size))
        data = json.dumps({"user": number % 17, "text": text}).encode()
        key = chance.randbytes(4)
        found.append((key, mask_slowly(data, key)))
    return found


def serve(mask: Mask, received: list[tuple[bytes, bytes]]) -> int:
    """Unmask each message, count its words, and prepare the answer."""
    words = 0
    for key, payload in received:
        message = json.loads(mask(payload, key))
        words += len(message["text"].split())
        json.dumps({"user": message["user"], "words": words})
    return words
