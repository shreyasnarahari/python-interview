# rejected by: test_nothing_is_shared
import copy
from typing import Any

DEFAULTS: dict[str, Any] = {
    "retries": 3,
    "theme": {"dark": False, "font": {"name": "serif", "size": 12}},
    "languages": ["en"],
}


def _combine(defaults: dict[str, Any], own: dict[str, Any]) -> dict[str, Any]:
    result = {**defaults, **own}
    for key in defaults.keys() & own.keys():
        if isinstance(defaults[key], dict) and isinstance(own[key], dict):
            result[key] = _combine(defaults[key], own[key])
    return result


def settings_for(own: dict[str, Any]) -> dict[str, Any]:
    return _combine(copy.deepcopy(DEFAULTS), own)
