import json
from types import ModuleType

import pytest


def test_all_versions(subject: ModuleType) -> None:
    game = subject.Game
    assert subject.load('{"name": "ada", "points": 5}') == game("ada", 5)
    assert subject.load('{"version": 2, "player": "ada", "points": 5}') == game("ada", 5, 1)
    text = '{"version": 3, "player": "ada", "points": 5, "level": 4}'
    assert subject.load(text) == game("ada", 5, 4)


def test_a_round_trip(subject: ModuleType) -> None:
    game = subject.Game("ada", 7, 3, {"color": ["red"], "name": "a field of ours"})
    assert subject.load(subject.save(game)) == game
    assert json.loads(subject.save(game))["version"] == 3


@pytest.mark.parametrize("version", [None, 2, 3])
def test_unknown_fields_are_kept(subject: ModuleType, version: int | None) -> None:
    data = {"points": 1, "level": 1, "mods": {"a": 1}}
    data |= {"name": "ada"} if version is None else {"version": version, "player": "ada"}
    game = subject.load(json.dumps(data))
    assert game.extra == {"mods": {"a": 1}}
    assert json.loads(subject.save(game))["mods"] == {"a": 1}


@pytest.mark.parametrize("version", [4, 0, 99, "3", None, True])
def test_other_versions(subject: ModuleType, version: object) -> None:
    text = json.dumps({"version": version, "player": "ada", "points": 5, "level": 4, "name": "a"})
    with pytest.raises(subject.SaveError, match="version"):
        subject.load(text)


@pytest.mark.parametrize(
    ("text", "field"),
    [
        ('{"points": 5}', "name"),
        ('{"name": "ada"}', "points"),
        ('{"version": 2, "points": 5}', "player"),
        ('{"version": 3, "player": "ada", "points": 5}', "level"),
        ('{"version": 3, "player": "ada", "points": "5", "level": 1}', "points"),
        ('{"version": 3, "player": null, "points": 5, "level": 1}', "player"),
        ("[]", ""),
        ("5", ""),
        ("{", ""),
    ],
)
def test_wrong_files(subject: ModuleType, text: str, field: str) -> None:
    with pytest.raises(subject.SaveError, match=field):
        subject.load(text)
