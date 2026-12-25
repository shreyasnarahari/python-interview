"""Reference for tokens-that-expire.

A default value is computed once, when "def" runs. All tokens had the age of the process.

datetime.now() follows the clock on the wall, which goes back by an hour in autumn, and by a second
now and then. For durations, time.monotonic() is the right clock. Passing it in makes the class
testable: the old tests could only have found the bug by running for an hour.

cleanup() changed the dictionary while looping over it, and returned the wrong number.
"""

import secrets
import time
from collections.abc import Callable
from datetime import timedelta


class TokenStore:
    def __init__(
        self,
        lifetime: timedelta = timedelta(hours=1),
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.lifetime = lifetime
        self._clock = clock
        self._ends: dict[str, float] = {}

    def create(self) -> str:
        token = secrets.token_hex(8)
        self._ends[token] = self._clock() + self.lifetime.total_seconds()
        return token

    def is_valid(self, token: str) -> bool:
        return token in self._ends and self._clock() < self._ends[token]

    def cleanup(self) -> int:
        expired = [token for token in self._ends if not self.is_valid(token)]
        for token in expired:
            del self._ends[token]
        return len(expired)
