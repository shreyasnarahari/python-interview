import gc
import weakref
from collections.abc import Callable, Iterator
from types import ModuleType
from typing import Any

import pytest


@pytest.fixture(autouse=True)
def without_the_collector() -> Iterator[None]:
    gc.collect()
    gc.disable()
    yield
    gc.enable()


@pytest.mark.keeps
def test_summaries_are_remembered(subject: ModuleType) -> None:
    pages = ["a", "b"]
    session = subject.Session("ada", pages)
    first = session.summary("en")
    assert first == "ada [en]: 2 pages"
    pages.append("c")
    assert session.summary("en") is first
    assert session.summary("de") == "ada [de]: 3 pages"
    assert subject.Session("ada", []).summary("en") == "ada [en]: 0 pages"


USES: dict[str, Callable[[Any], object]] = {
    "nothing": lambda session: None,
    "a summary": lambda session: session.summary("en"),
    "a callback": lambda session: session.on_close(lambda: None),
    "closing": lambda session: session.close(),
    "counting": lambda session: type(session).open_sessions(),
}


@pytest.mark.parametrize("use", USES)
def test_unused_sessions_are_freed_at_once(subject: ModuleType, use: str) -> None:
    session = subject.Session("ada", ["page"] * 100)
    USES[use](session)
    seen = weakref.ref(session)
    del session
    assert seen() is None


def test_open_sessions(subject: ModuleType) -> None:
    before = subject.Session.open_sessions()
    one, two = subject.Session("a", []), subject.Session("b", [])
    assert subject.Session.open_sessions() == before + 2
    one.close()
    assert subject.Session.open_sessions() == before + 1
    del two
    assert subject.Session.open_sessions() == before


def test_closing_once(subject: ModuleType) -> None:
    calls: list[str] = []
    session = subject.Session("a", [])
    session.on_close(lambda: calls.append("first"))
    session.on_close(lambda: calls.append("second"))
    session.close()
    session.close()
    assert calls == ["first", "second"]
