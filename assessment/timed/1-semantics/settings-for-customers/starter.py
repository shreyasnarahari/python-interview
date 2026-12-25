"""Time: 15 minutes.

Symptom: customer "ada" has switched the dark theme on. Since then, new customers have it, too. And
customer "bob", who has set the number of retries to 0, still gets 3 retries.

settings_for(own) combines the defaults with what a customer has set. It should:

- take the customer's value for each key that is there, also if it is 0, False, None or empty;
- go into dictionaries inside of dictionaries, and combine these in the same way. All other values,
  lists included, are replaced as a whole. If only one side has a dictionary, the customer wins;
- return something that shares nothing with DEFAULTS or with own: whatever somebody changes in the
  result, nobody else sees it;
- not change its argument.
"""

from typing import Any

DEFAULTS: dict[str, Any] = {
    "retries": 3,
    "theme": {"dark": False, "font": {"name": "serif", "size": 12}},
    "languages": ["en"],
}


def settings_for(own: dict[str, Any]) -> dict[str, Any]:
    result = DEFAULTS.copy()
    for key, value in own.items():
        if isinstance(value, dict):
            result[key].update(value)
        else:
            result[key] = value or DEFAULTS.get(key)
    return result
