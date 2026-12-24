from pathlib import Path

from tests.helpers import load_module

solution = load_module(Path(__file__).with_name("solution.py"))


def test_instruction_names() -> None:
    def identity(value: object) -> object:
        return value

    names = solution.instruction_names(identity)
    assert names[-1] == "RETURN_VALUE"
    assert any(name.startswith("LOAD_FAST") for name in names)
