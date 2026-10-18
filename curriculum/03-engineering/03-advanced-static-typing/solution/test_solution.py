from pathlib import Path

from tests.helpers import load_module

solution = load_module(Path(__file__).with_name("solution.py"))


def test_trace() -> None:
    @solution.trace
    def add(left: int, right: int = 0) -> int:
        """Add integers."""
        return left + right

    assert add(2, right=4) == 6
    assert add.__name__ == "add"
    assert add.__doc__ == "Add integers."
