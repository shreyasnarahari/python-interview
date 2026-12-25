# rejected by: test_the_lifetime_begins_with_the_call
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
        start = clock()
        self._clock = clock
        self._start = start
        self._ends: dict[str, float] = {}

    def create(self) -> str:
        token = secrets.token_hex(8)
        self._ends[token] = self._start + self.lifetime.total_seconds()
        return token

    def is_valid(self, token: str) -> bool:
        return token in self._ends and self._clock() < self._ends[token]

    def cleanup(self) -> int:
        expired = [token for token in self._ends if not self.is_valid(token)]
        for token in expired:
            del self._ends[token]
        return len(expired)
