"""Cut a stream of bytes into messages without copying what is in them."""

from collections.abc import Iterator


class Receiver:
    """Collect bytes as they arrive from a connection, and give out complete messages.

    A message is one byte for its kind, four bytes for the length of the payload (unsigned, big
    end first), and the payload.

        receiver = Receiver()
        while data := connection.recv(65536):
            receiver.feed(data)
            for kind, payload in receiver.messages():
                handle(kind, payload)

    - Data arrives in pieces of any size. What is not complete yet waits for the next feed().
      Every message is given out exactly once.
    - payload is a read-only memoryview of the receiver's own buffer. Its bytes are not copied.
    - A payload is valid until the loop goes on or ends. Then the receiver releases it, even if
      somebody still has a reference, so that a mistake is an error and not a wrong result.
    - The loop may end early, through break or an exception. The message that was being handled
      counts as given out. A later call of messages() goes on with the next one.
    - Handled messages must not stay in memory: feed() removes them from the buffer.
    - If somebody has made a view of their own from a payload, such as payload[4:], and still has
      it, the buffer cannot change its size. Then feed() raises BufferError and changes nothing.
      Once that view is gone, the same data can be fed again.
    - If a length is above the limit, messages() raises ValueError as soon as the first five bytes
      are there. It must not wait for data that would fill the memory. Messages before that one
      are given out first.
    """

    def __init__(self, limit: int = 1 << 24) -> None:
        raise NotImplementedError

    def feed(self, data: bytes) -> None:
        raise NotImplementedError

    def messages(self) -> Iterator[tuple[int, memoryview]]:
        raise NotImplementedError
