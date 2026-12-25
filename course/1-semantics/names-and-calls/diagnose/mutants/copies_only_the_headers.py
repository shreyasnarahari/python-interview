# rejected by: test_the_original_does_not_change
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
    envelope.tags.append("retry")
    return replace(
        envelope,
        headers={**envelope.headers, "attempt": str(attempt)},
    )
