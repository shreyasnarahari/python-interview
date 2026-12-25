import hashlib
import tomllib
from collections.abc import Iterable
from pathlib import Path
from types import ModuleType

import pytest

GATE = Path(__file__).parents[1]
OLD = (GATE / "shelf_old.py").read_text(encoding="utf-8")
CHANGES = {
    change["id"]: change
    for change in tomllib.loads((GATE / "changes.toml").read_text(encoding="utf-8"))["change"]
}
# The breaking changes, in a form that you cannot read by accident: ids sorted, joined by spaces.
BREAKING = "c1d9c0aff84aa55e4ca46bd1dfe2df3931f228baa631c1f46bcff461a2e15d66"


def library(changes: Iterable[str]) -> ModuleType:
    source = OLD
    for name in changes:
        change = CHANGES[name]
        for old, new in zip(change["old"], change["new"], strict=True):
            assert source.count(old) == 1, f"{name} does not fit to the source"
            source = source.replace(old, new)
    module = ModuleType("shelf")
    exec(compile(source, "shelf.py", "exec"), module.__dict__)
    return module


def test_a_verdict_for_each_change(subject: ModuleType) -> None:
    assert set(subject.VERDICTS) == set(CHANGES)
    short = [name for name, verdict in subject.VERDICTS.items() if len(verdict.reason) < 40]
    assert short == [], "say why, also for a change that breaks nobody"


def test_the_verdicts_are_right(subject: ModuleType) -> None:
    breaking = sorted(name for name, verdict in subject.VERDICTS.items() if verdict.breaking)
    digest = hashlib.sha256(" ".join(breaking).encode()).hexdigest()
    assert digest == BREAKING, "at least one verdict is wrong"


def test_each_breaking_change_has_a_client(subject: ModuleType) -> None:
    breaking = {name for name, verdict in subject.VERDICTS.items() if verdict.breaking}
    assert breaking and set(subject.CLIENTS) == breaking


def test_clients_work_with_the_old_version(subject: ModuleType) -> None:
    assert subject.CLIENTS
    for client in subject.CLIENTS.values():
        client(library([]))


def test_clients_fail_because_of_their_change(subject: ModuleType) -> None:
    assert subject.CLIENTS
    for name, client in subject.CLIENTS.items():
        with pytest.raises(Exception) as caught:  # noqa: B017  it may be any error of a client
            client(library([name]))
        assert not isinstance(caught.value, NotImplementedError)


def test_clients_fail_for_no_other_reason(subject: ModuleType) -> None:
    assert subject.CLIENTS
    for name, client in subject.CLIENTS.items():
        others = [other for other in CHANGES if other != name]
        try:
            client(library(others))
        except Exception as error:
            pytest.fail(f"the client for {name!r} fails without this change: {error!r}")
        for other in others:
            client(library([other]))
