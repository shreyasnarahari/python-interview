# rejected by: test_arguments_are_copied
from collections.abc import Mapping
from dataclasses import dataclass, replace


@dataclass
class Envelope:
    payload: bytearray
    headers: dict[str, str]
    tags: list[str]


def new_envelope(
    payload: bytearray, headers: Mapping[str, str] | None = None, tags: list[str] | None = None
) -> Envelope:
    return Envelope(
        payload, dict(headers or {}), (list(tags) if tags else tags) if tags is not None else []
    )


def for_retry(envelope: Envelope) -> Envelope:
    attempt = int(envelope.headers.get("attempt", "0")) + 1
    return replace(
        envelope,
        headers={**envelope.headers, "attempt": str(attempt)},
        tags=[*envelope.tags, "retry"],
    )
