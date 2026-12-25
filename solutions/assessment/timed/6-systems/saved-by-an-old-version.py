"""Reference for saved-by-an-old-version.

A saved file is a client of an old version that cannot be updated. Each step below turns one format
into the next one, and only the last format is read. A fourth version adds one function, and the
others stay as they are.

save() forgot the version, so its files looked like version 1. It also threw away what it did not
know, and that is how a round trip through an older program destroys data.
"""

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any


class SaveError(ValueError):
    pass


@dataclass
class Game:
    player: str
    points: int
    level: int = 1
    extra: dict[str, Any] = field(default_factory=dict)


VERSION = 3


def _from_1(data: dict[str, Any]) -> dict[str, Any]:
    if "name" not in data:
        raise SaveError("the field name is missing")
    rest = {key: value for key, value in data.items() if key != "name"}
    return {**rest, "player": data["name"]}


def _from_2(data: dict[str, Any]) -> dict[str, Any]:
    return {"level": 1, **data}


_STEPS: dict[int, Callable[[dict[str, Any]], dict[str, Any]]] = {1: _from_1, 2: _from_2}


def _take[T](data: dict[str, Any], name: str, kind: type[T]) -> T:
    if name not in data:
        raise SaveError(f"the field {name} is missing")
    value = data.pop(name)
    if type(value) is not kind:
        raise SaveError(f"the field {name} must be {kind.__name__}")
    return value


def load(text: str) -> Game:
    try:
        data = json.loads(text)
    except ValueError as error:
        raise SaveError("this is not JSON") from error
    if not isinstance(data, dict):
        raise SaveError("this is not a saved game")
    version = _take(data, "version", int) if "version" in data else 1
    if version not in range(1, VERSION + 1):
        raise SaveError(f"this file has version {version}, and this program knows up to {VERSION}")
    for step in range(version, VERSION):
        data = _STEPS[step](data)
    player, points = _take(data, "player", str), _take(data, "points", int)
    return Game(player, points, _take(data, "level", int), extra=data)


def save(game: Game) -> str:
    known = {"player": game.player, "points": game.points, "level": game.level}
    return json.dumps({**game.extra, "version": VERSION, **known})
