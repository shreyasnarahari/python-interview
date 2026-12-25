import sys
from typing import Any

import pytest

from tests.class_sources import FUTURE, module_from

STYLES = pytest.mark.parametrize("first_line", ["", FUTURE], ids=["plain", "future import"])

# The first symptom shows only from 3.14 on, and not with the future import. In all other cases,
# the starter passes the tests for it.
OLD_WAY = [pytest.mark.keeps] if sys.version_info < (3, 14) else []
FIRST_SYMPTOM = pytest.mark.parametrize(
    "first_line",
    [
        pytest.param("", marks=OLD_WAY, id="plain"),
        pytest.param(FUTURE, marks=pytest.mark.keeps, id="future import"),
    ],
)


def tools(subject: Any) -> dict[str, object]:
    return {name: getattr(subject, name) for name in ("settings", "names_of", "type_of")}


@FIRST_SYMPTOM
def test_names_of_the_class_itself(subject: Any, first_line: str) -> None:
    source = """
class Base:
    debug: bool = False

@settings
class Server(Base):
    port: int = 80
    host: str = "localhost"
    note = "not annotated"

@settings
class Child(Server):
    level: int = 1
"""
    with module_from(first_line + source, **tools(subject)) as module:
        assert subject.names_of(module.Server) == ("port", "host")
        assert subject.names_of(module.Child) == ("level",)
        assert module.Server.port == 80


@pytest.mark.keeps
def test_a_class_without_annotations(subject: Any) -> None:
    source = """
class Base:
    port: int = 80

@settings
class Empty(Base):
    pass
"""
    with module_from(source, **tools(subject)) as module:
        assert subject.names_of(module.Empty) == ()


@FIRST_SYMPTOM
def test_types_on_request(subject: Any, first_line: str) -> None:
    source = """
@settings
class Server:
    port: int = 80
    names: list[str] = None
"""
    with module_from(first_line + source, **tools(subject)) as module:
        assert subject.type_of(module.Server, "port") is int
        assert subject.type_of(module.Server, "names") == list[str]
        with pytest.raises(KeyError):
            subject.type_of(module.Server, "color")


@FIRST_SYMPTOM
def test_types_of_a_base_class(subject: Any, first_line: str) -> None:
    source = """
class Base:
    port: int = 80

@settings
class Server(Base):
    name: str = ""
"""
    with module_from(first_line + source, **tools(subject)) as module:
        assert subject.type_of(module.Server, "name") is str
        with pytest.raises(KeyError):
            subject.type_of(module.Server, "port")


@STYLES
def test_names_that_are_defined_later(subject: Any, first_line: str) -> None:
    source = """
@settings
class Server:
    backup: "Server | None" = None
    logger: "Logger | None" = None

class Logger:
    pass
"""
    with module_from(first_line + source, **tools(subject)) as module:
        assert subject.names_of(module.Server) == ("backup", "logger")
        assert subject.type_of(module.Server, "backup") == module.Server | None
        assert subject.type_of(module.Server, "logger") == module.Logger | None


def test_a_name_that_never_appears(subject: Any) -> None:
    source = """
@settings
class Server:
    logger: "Logger" = None
"""
    with module_from(source, **tools(subject)) as module:
        assert subject.names_of(module.Server) == ("logger",)
        with pytest.raises(NameError):
            subject.type_of(module.Server, "logger")


def test_decorating_runs_nothing(subject: Any) -> None:
    effects: list[str] = []
    source = """
@settings
class Trap:
    x: "effects.append('ran')" = 1
"""
    with module_from(source, effects=effects, **tools(subject)) as module:
        assert subject.names_of(module.Trap) == ("x",)
    assert effects == []
