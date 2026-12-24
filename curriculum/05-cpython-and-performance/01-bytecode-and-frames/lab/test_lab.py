from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("starter.py"))


def test_instruction_names() -> None:
    def identity(value: object) -> object:
        return value

    names = starter.instruction_names(identity)
    assert names[-1] == "RETURN_VALUE"
    assert any(name.startswith("LOAD_FAST") for name in names)
