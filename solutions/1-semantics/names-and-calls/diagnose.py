"""Reference for names-and-calls/diagnose.

1. replace() creates a new envelope and puts the *same* objects into its fields. The two
   envelopes are different, but they share one dict and one list. Changing these through one name
   changes what the other one sees.
2. A default is created once, when "def" runs, and used by every call. Every envelope without
   tags had the same list.

copy.deepcopy(envelope) would repair the first symptom and copy the payload as well. It also hides
the question that matters: which parts belong to one envelope, and which are shared on purpose?
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace


@dataclass
class Envelope:
    payload: bytearray
    headers: dict[str, str]
    tags: list[str]


def new_envelope(
    payload: bytearray, headers: Mapping[str, str] | None = None, tags: Iterable[str] = ()
) -> Envelope:
    return Envelope(payload, dict(headers or {}), list(tags))


def for_retry(envelope: Envelope) -> Envelope:
    attempt = int(envelope.headers.get("attempt", "0")) + 1
    return replace(
        envelope,
        headers={**envelope.headers, "attempt": str(attempt)},
        tags=[*envelope.tags, "retry"],
    )
