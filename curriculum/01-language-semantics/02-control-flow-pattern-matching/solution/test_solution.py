from pathlib import Path

import pytest

from tests.helpers import load_module

solution = load_module(Path(__file__).with_name("solution.py"))


def test_commands() -> None:
    assert solution.run_command("stop") == "stopped"
    assert solution.run_command(["get", "user"]) == "value for user"
    assert solution.run_command(["set", "x", "1"]) == "x=1"
    with pytest.raises(ValueError):
        solution.run_command([])
    with pytest.raises(ValueError):
        solution.run_command(["get"])
