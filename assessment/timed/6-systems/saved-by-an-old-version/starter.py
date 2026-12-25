"""Time: 20 minutes.

Symptom: since the update to version 3 of our program, some users cannot open their saved games.
Others can, but have lost their name. One who went back to version 2 has destroyed a file.

load(text) reads a saved game, and save(game) writes one. The format has changed twice:

- version 1 had no field "version". The fields were name and points;
- version 2 has {"version": 2, "player": ..., "points": ...};
- version 3 has {"version": 3, "player": ..., "points": ..., "level": ...}.

What must hold:

- load() reads all three. A game without a level has level 1. A missing or wrong field is a
  SaveError that names the field;
- a file from a later version is a SaveError that says so. Never guess;
- fields that load() does not know are kept in Game.extra, and save() writes them back;
- save() always writes version 3, and load(save(game)) == game.
"""

import json
from dataclasses import dataclass, field
from typing import Any


class SaveError(ValueError):
    """This file cannot be read."""


@dataclass
class Game:
    player: str
    points: int
    level: int = 1
    extra: dict[str, Any] = field(default_factory=dict)


def load(text: str) -> Game:
    data = json.loads(text)
    return Game(data.get("player", "?"), data["points"], data["level"])


def save(game: Game) -> str:
    return json.dumps({"player": game.player, "points": game.points, "level": game.level})
