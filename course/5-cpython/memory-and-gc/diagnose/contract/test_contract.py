import gc
import weakref
from collections.abc import Iterator
from types import ModuleType

import pytest

DAMAGED = b"+\x02x1"
UNKNOWN = b"*\x0212"


@pytest.fixture(autouse=True)
def without_the_collector() -> Iterator[None]:
    gc.collect()
    gc.disable()
    yield
    gc.enable()


@pytest.mark.keeps
def test_adds_up_what_arrives_in_pieces(subject: ModuleType) -> None:
    session = subject.Sessions().get("ada")
    for byte in b"+\x0212-\x013":
        session.receive(bytes([byte]))
    assert (session.total, session.last_error) == (9, None)


@pytest.mark.keeps
def test_one_session_for_each_user(subject: ModuleType) -> None:
    sessions = subject.Sessions()
    ada, bob = sessions.get("ada"), sessions.get("bob")
    ada.receive(b"+\x015")
    assert sessions.get("ada") is ada and bob is not ada
    assert (sessions.get("ada").total, bob.total, len(sessions)) == (5, 0, 2)


@pytest.mark.parametrize(
    ("record", "error", "text"), [(DAMAGED, ValueError, "x1"), (UNKNOWN, KeyError, "*")]
)
def test_goes_on_after_a_damaged_record(
    subject: ModuleType, record: bytes, error: type[Exception], text: str
) -> None:
    session = subject.Sessions().get("ada")
    session.receive(b"+\x011" + record + b"+\x012" + b"+\x02")
    assert session.total == 3
    session.receive(b"10")
    session.receive(b"-\x011")
    assert session.total == 12, "a record was lost or handled twice"
    assert isinstance(session.last_error, error)
    assert text in str(session.last_error)


def test_a_record_without_digits_at_the_end(subject: ModuleType) -> None:
    session = subject.Sessions().get("ada")
    session.receive(b"+\x011+\x00")
    assert (session.total, type(session.last_error)) == (1, ValueError)


@pytest.mark.parametrize("data", [b"", b"+\x011", DAMAGED, UNKNOWN], ids=str)
def test_unused_sessions_are_freed_at_once(subject: ModuleType, data: bytes) -> None:
    sessions = subject.Sessions()
    session = sessions.get("ada")
    try:
        session.receive(data)
    except BufferError:
        pass  # that is the other symptom
    assert len(sessions) == 1
    reference = weakref.ref(session)
    del session
    assert reference() is None, "something still holds the session"
    assert len(sessions) == 0
    assert sessions.get("ada").total == 0
