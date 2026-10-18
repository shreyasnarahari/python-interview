from pathlib import Path

import pytest

from tests.helpers import load_module

pytestmark = pytest.mark.exercise
starter = load_module(Path(__file__).with_name("starter.py"))


def test_modern_api_normalizes_and_validates() -> None:
    user = starter.User(7, " Ada ")
    assert user == starter.User(user_id=7, display_name="Ada", active=True)
    with pytest.raises(TypeError, match="user_id"):
        starter.User(True, "Ada")
    with pytest.raises(ValueError, match="positive"):
        starter.User(0, "Ada")
    with pytest.raises(TypeError, match="display_name"):
        starter.User(7, None)
    with pytest.raises(ValueError, match="blank"):
        starter.User(7, " ")
    with pytest.raises(TypeError, match="active"):
        starter.User(7, "Ada", active=1)


def test_deprecated_path_matches_new_behavior_and_warns_at_caller() -> None:
    with pytest.warns(DeprecationWarning, match="deprecated") as caught:
        legacy = starter.make_user("7: Ada ", 1)
    assert legacy == starter.User(7, "Ada")
    assert caught[0].filename == __file__

    with pytest.warns(DeprecationWarning):
        inactive = starter.make_user("8:Grace", 0)
    assert inactive == starter.User(8, "Grace", active=False)


def test_deprecated_path_validates_input() -> None:
    for record in ("7", "not-an-id:Ada", "7: ", "١:Ada"):
        with pytest.warns(DeprecationWarning), pytest.raises(ValueError):
            starter.make_user(record)
    with pytest.warns(DeprecationWarning), pytest.raises(TypeError):
        starter.make_user(None)
    with pytest.warns(DeprecationWarning), pytest.raises(TypeError):
        starter.make_user("7:Ada", True)
    with pytest.warns(DeprecationWarning), pytest.raises(ValueError):
        starter.make_user("7:Ada", 2)
