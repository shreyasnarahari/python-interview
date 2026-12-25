from types import ModuleType
from typing import Any

import pytest


def one(revision: object = 1, **changes: object) -> dict[str, object]:
    return {"user_id": "ada", "email_enabled": True, "revision": revision, **changes}


def two(revision: object = 1, email: object = True, sms: object = True) -> dict[str, object]:
    return {"user_id": "ada", "channels": {"email": email, "sms": sms}, "revision": revision}


def test_both_versions(subject: ModuleType) -> None:
    state = subject.PreferenceState
    assert subject.apply_update(None, one()) == state("ada", True, False, 1)
    assert subject.apply_update(None, two(0, False, True)) == state("ada", False, True, 0)
    mixed = {**two(2, False, True), "email_enabled": "ignored", "theme": ["dark"]}
    assert subject.apply_update(None, mixed) == state("ada", False, True, 2)


MISSING = object()
WRONG: list[tuple[dict[str, Any], str]] = [
    ({}, "user_id"),
    (one(user_id=""), "user_id"),
    (one(user_id=5), "user_id"),
    (one(email_enabled="secret"), "email_enabled"),
    (one(email_enabled=1), "email_enabled"),
    ({"user_id": "ada", "revision": 1}, "email_enabled"),
    (one("secret"), "revision"),
    (one(True), "revision"),
    (one(1.0), "revision"),
    (one(-1), "revision"),
    (one(channels="secret"), "channels"),
    (one(channels=None), "channels"),
    (two(1, None, True), "channels.email"),
    (two(1, True, 0), "channels.sms"),
    ({"user_id": "ada", "revision": 1, "channels": {"email": True}}, "channels.sms"),
]


@pytest.mark.parametrize(("payload", "path"), WRONG, ids=[str(item[0])[:50] for item in WRONG])
def test_wrong_payloads(subject: ModuleType, payload: dict[str, Any], path: str) -> None:
    current = subject.PreferenceState("ada", True, True, 100)
    for state in (None, current):
        with pytest.raises(subject.PayloadError) as caught:
            subject.apply_update(state, payload)
        assert caught.value.path == path
        assert path in str(caught.value) and "secret" not in str(caught.value)


def test_revisions(subject: ModuleType) -> None:
    first = subject.apply_update(None, two(3))
    second = subject.apply_update(first, two(5, sms=False))
    assert (second.revision, second.sms, first.sms) == (5, False, True)
    assert subject.apply_update(second, two(4)) is second
    assert subject.apply_update(second, two(5, sms=False)) is second
    assert subject.apply_update(second, one(5)) is second, "version 1 says the same"


def test_conflicts(subject: ModuleType) -> None:
    current = subject.apply_update(None, two(3))
    for payload in (two(3, sms=False), one(3)):
        with pytest.raises(subject.ConflictError):
            subject.apply_update(current, payload)


def test_another_user(subject: ModuleType) -> None:
    current = subject.apply_update(None, two(3))
    for revision in (2, 3, 4):
        with pytest.raises(ValueError) as caught:
            subject.apply_update(current, {**two(revision), "user_id": "bob"})
        assert not isinstance(caught.value, subject.PayloadError)
