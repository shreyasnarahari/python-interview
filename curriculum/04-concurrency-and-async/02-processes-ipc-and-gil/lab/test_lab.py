import multiprocessing
from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("starter.py"))


@pytest.mark.skipif("fork" not in multiprocessing.get_all_start_methods(), reason="needs fork")
def test_process_square_sum() -> None:
    assert starter.square_sum(100) == 328350
    assert starter.process_square_sum(100) == 328350
    with pytest.raises(ValueError):
        starter.process_square_sum(-1)
