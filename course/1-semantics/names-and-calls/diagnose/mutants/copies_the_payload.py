# rejected by: test_the_payload_is_shared
import copy
from collections.abc import Iterable, Mapping
from dataclasses import dataclass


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
    retry = copy.deepcopy(envelope)
    retry.headers["attempt"] = str(attempt)
    retry.tags.append("retry")
    return retry
