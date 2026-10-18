from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("starter.py"))


def test_commands() -> None:
    assert starter.run_command("stop") == "stopped"
    assert starter.run_command(["get", "user"]) == "value for user"
    assert starter.run_command(["set", "x", "1"]) == "x=1"
    with pytest.raises(ValueError):
        starter.run_command([])
    with pytest.raises(ValueError):
        starter.run_command(["get"])
