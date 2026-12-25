"""Reference for settings-for-customers.

dict.copy() copies one level. result["theme"] was the dictionary of the defaults, and update()
changed it for everybody. "value or default" asks whether a value is true, not whether it is there.

Combining first and copying at the end is simpler than copying in the right places on the way.
"""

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
    return copy.deepcopy(_combine(DEFAULTS, own))
