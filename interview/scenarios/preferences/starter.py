"""CI4: updates of preferences, in two formats. See ../../company-inspired/exercises.md."""

from collections.abc import Mapping
from dataclasses import dataclass


class PayloadError(ValueError):
    """The payload is wrong. "path" says where, for example "channels.sms"."""

    def __init__(self, path: str, reason: str) -> None:
        super().__init__(f"{path}: {reason}")
        self.path = path


class ConflictError(Exception):
    """The same revision says something else than what is stored."""


@dataclass(frozen=True)
class PreferenceState:
    user_id: str
    email: bool
    sms: bool
    revision: int


def apply_update(current: PreferenceState | None, payload: Mapping[str, object]) -> PreferenceState:
    """Check a payload, and return the state after it.

    Version 1 has user_id, email_enabled and revision, and turns sms off. Version 2 has user_id,
    revision and channels, an object with email and sms. A payload with channels is version 2, and
    then email_enabled is an unknown field like any other. Unknown fields are ignored.

    - user_id is a string that is not empty, the channels are true or false, and revision is an
      integer from 0 on. True is not an integer here. Anything else, or a missing field, raises
      PayloadError with the path of the field. Its text never repeats the value.
    - A payload is checked completely before anything else, also if it is old.
    - A higher revision replaces the state. A lower one changes nothing: return current itself.
    - The same revision with the same content changes nothing either. With other content, raise
      ConflictError.
    - If current belongs to another user, the caller has made a mistake: raise ValueError that is
      not a PayloadError.
    """
    raise NotImplementedError
