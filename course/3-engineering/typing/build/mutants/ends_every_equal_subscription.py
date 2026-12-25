# rejected by: test_each_subscription_ends_on_its_own
from collections.abc import Callable


class EventBus:
    def __init__(self) -> None:
        # Each entry returns whether the event was one of its own.
        self._deliveries: list[Callable[[object], bool]] = []
        self._owners: list[tuple[Callable[[object], bool], object]] = []

    def subscribe[E](self, kind: type[E], handler: Callable[[E], None]) -> Callable[[], None]:
        def deliver(event: object) -> bool:
            if not isinstance(event, kind):
                return False
            handler(event)
            return True

        def unsubscribe() -> None:
            for other, owner in self._owners:
                if owner == handler and other in self._deliveries:
                    self._deliveries.remove(other)

        self._deliveries.append(deliver)
        self._owners.append((deliver, handler))
        return unsubscribe

    def on[E](self, kind: type[E]) -> Callable[[Callable[[E], None]], Callable[[E], None]]:
        def decorate(handler: Callable[[E], None]) -> Callable[[E], None]:
            self.subscribe(kind, handler)
            return handler

        return decorate

    def publish(self, event: object) -> int:
        return sum([deliver(event) for deliver in tuple(self._deliveries)])
