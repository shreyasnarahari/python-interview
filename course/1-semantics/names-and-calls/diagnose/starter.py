"""Two symptoms in a message queue.

1. "A worker gave a message back for another try. Since then, the original says that it is a
   retry, too, and it was the only copy that we had not sent."
2. "New messages arrive with tags that nobody gave them. More of them every hour."

new_envelope() and for_retry() should:

- new_envelope(payload) creates an envelope without headers and tags. Headers and tags that are
  passed in are copied, so the caller can go on using them;
- for_retry(envelope) returns a new envelope of the same class with one more tag "retry", and the
  header "attempt" increased by one. The first retry is attempt "1". All other fields are taken
  over, also those that a subclass adds;
- for_retry() never changes the original, and later changes of one envelope never show up in the
  other;
- the payload can be large. Both envelopes must contain the same object, not a copy.

Before you change anything, print id(envelope.tags) for the original and the retry, and look at
new_envelope.__defaults__ after a few calls.
"""

from dataclasses import dataclass, replace


@dataclass
class Envelope:
    payload: bytearray
    headers: dict[str, str]
    tags: list[str]


def new_envelope(
    payload: bytearray,
    headers: dict[str, str] = {},
    tags: list[str] = [],
) -> Envelope:
    return Envelope(payload, headers, tags)


def for_retry(envelope: Envelope) -> Envelope:
    retry = replace(envelope)
    retry.headers["attempt"] = str(int(retry.headers.get("attempt", "0")) + 1)
    retry.tags.append("retry")
    return retry
