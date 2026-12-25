"""Gate: find a bug with a state machine. See brief.md.

To let your machine search in lru.py, run this file:

    uv run python work/3-engineering/testing-and-debugging/gate.py
"""

import importlib.util
from pathlib import Path
from typing import Any

from hypothesis import settings
from hypothesis.stateful import RuleBasedStateMachine, run_state_machine_as_test

# The capacity, and at most 5 steps such as ("put", "a", 1), ("get", "a") or ("keys",).
COUNTEREXAMPLE: tuple[int, list[tuple[Any, ...]]] = (1, [])
CAUSE = ""


def make_machine(cache_class: Any) -> type[RuleBasedStateMachine]:
    """Return a state machine that compares caches of this class with a model."""
    raise NotImplementedError


def load_lru() -> Any:
    here = Path(__file__).resolve()
    folder = "course/3-engineering/testing-and-debugging/gate"
    [path] = [up / folder / "lru.py" for up in here.parents if (up / folder / "lru.py").is_file()]
    spec = importlib.util.spec_from_file_location("lru", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.LruCache


if __name__ == "__main__":
    options = settings(max_examples=1000, stateful_step_count=30)
    run_state_machine_as_test(make_machine(load_lru()), settings=options)
