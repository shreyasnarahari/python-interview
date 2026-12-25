# rejected by: test_wrong_payloads
from collections.abc import Mapping
from dataclasses import dataclass


class PayloadError(ValueError):
    def __init__(self, path: str, reason: str) -> None:
        super().__init__(f"{path}: {reason}")
        self.path = path


class ConflictError(Exception):
    pass


@dataclass(frozen=True)
class PreferenceState:
    user_id: str
    email: bool
    sms: bool
    revision: int


def _field[T](fields: Mapping[str, object], name: str, kind: type[T], prefix: str = "") -> T:
    path = f"{prefix}{name}"
    if name not in fields:
        raise PayloadError(path, "is missing")
    value = fields[name]
    if not isinstance(value, kind) or (kind is int and isinstance(value, bool)):
        raise PayloadError(path, f"must be {kind.__name__}, not {type(value).__name__}")
    return value


def _parse(payload: Mapping[str, object]) -> PreferenceState:
    user_id = _field(payload, "user_id", str)
    if not user_id:
        raise PayloadError("user_id", "must not be empty")
    revision = _field(payload, "revision", int)
    if revision < 0:
        raise PayloadError("revision", "must not be negative")
    if "channels" not in payload:
        return PreferenceState(user_id, _field(payload, "email_enabled", bool), False, revision)
    channels = payload["channels"]
    if not isinstance(channels, Mapping):
        raise PayloadError("channels", f"must be an object, not {type(channels).__name__}")
    email = _field(channels, "email", bool, "channels.")
    sms = _field(channels, "sms", bool, "channels.")
    return PreferenceState(user_id, email, sms, revision)


def apply_update(current: PreferenceState | None, payload: Mapping[str, object]) -> PreferenceState:
    if current is not None and payload.get("revision", 0) in range(current.revision):
        return current
    new = _parse(payload)
    if current is None:
        return new
    if current.user_id != new.user_id:
        raise ValueError("this update is for another user")
    if new.revision == current.revision and new != current:
        raise ConflictError(f"revision {new.revision} has other content already")
    return new if new.revision > current.revision else current
