"""Time: 15 minutes.

Symptom: tokens are valid for an hour. When the service has been running for more than an hour,
every new token has expired the moment it is created. The tests are green: they run for two seconds.
In autumn, there was also a night in which tokens lived for two hours.

A TokenStore should:

- create() a token that differs from all others, valid for "lifetime" from the moment of the call;
- say with is_valid(token) whether it exists and has not expired. At the very end of its lifetime,
  it has expired;
- forget expired tokens in cleanup(), and return how many these were;
- use the function "clock", if one is given, for every question about the time. It returns seconds
  that never go back, like time.monotonic, which is the default. So a test can move the time
  itself, and nobody has to wait.
"""

import secrets
from datetime import datetime, timedelta


class TokenStore:
    def __init__(self, lifetime: timedelta = timedelta(hours=1)) -> None:
        self.lifetime = lifetime
        self._created: dict[str, datetime] = {}

    def create(self, now: datetime = datetime.now()) -> str:
        token = secrets.token_hex(8)
        self._created[token] = now
        return token

    def is_valid(self, token: str) -> bool:
        return datetime.now() - self._created[token] < self.lifetime

    def cleanup(self) -> int:
        for token in self._created:
            if not self.is_valid(token):
                del self._created[token]
        return len(self._created)
