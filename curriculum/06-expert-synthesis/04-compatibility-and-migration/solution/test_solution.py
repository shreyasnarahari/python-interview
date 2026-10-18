from pathlib import Path

import pytest

from tests.helpers import load_module

solution = load_module(Path(__file__).with_name("solution.py"))


def test_modern_api_normalizes_and_validates() -> None:
    user = solution.User(7, " Ada ")
    assert user == solution.User(user_id=7, display_name="Ada", active=True)
    with pytest.raises(TypeError, match="user_id"):
        solution.User(True, "Ada")
    with pytest.raises(ValueError, match="positive"):
        solution.User(0, "Ada")
    with pytest.raises(TypeError, match="display_name"):
        solution.User(7, None)
    with pytest.raises(ValueError, match="blank"):
        solution.User(7, " ")
    with pytest.raises(TypeError, match="active"):
        solution.User(7, "Ada", active=1)


def test_deprecated_path_matches_new_behavior_and_warns_at_caller() -> None:
    with pytest.warns(DeprecationWarning, match="construct") as caught:
        legacy = solution.make_user("7: Ada ", 1)
    assert legacy == solution.User(7, "Ada")
    assert caught[0].filename == __file__

    with pytest.warns(DeprecationWarning):
        inactive = solution.make_user("8:Grace", 0)
    assert inactive == solution.User(8, "Grace", active=False)


def test_deprecated_path_validates_input() -> None:
    for record in ("7", "not-an-id:Ada", "7: ", "١:Ada"):
        with pytest.warns(DeprecationWarning), pytest.raises(ValueError):
            solution.make_user(record)
    with pytest.warns(DeprecationWarning), pytest.raises(TypeError):
        solution.make_user(None)
    with pytest.warns(DeprecationWarning), pytest.raises(TypeError):
        solution.make_user("7:Ada", True)
    with pytest.warns(DeprecationWarning), pytest.raises(ValueError):
        solution.make_user("7:Ada", 2)
